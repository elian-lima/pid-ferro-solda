  #include <Arduino.h>
#include <max6675.h>
#include <Preferences.h>

const int PIN_SCK = 18;
const int PIN_CS = 5;
const int PIN_SO = 19;
const int PIN_RELE = 26;
const bool RELE_ATIVO_ALTO = false;

const int PIN_PASSO = 33;
const int PIN_DIRECAO = 32;
const int PIN_ENABLE = 25;
const int PIN_SENSOR = 35;
const int PIN_VIBRACAO = 27;
const int NIVEL_VIBRACAO = HIGH;
portMUX_TYPE muxVibracao = portMUX_INITIALIZER_UNLOCKED;
volatile uint32_t eventosVibracao = 0;
volatile bool pulsoVibracao = false;
bool alarmeVibracao = false;
bool pararPorVibracao = false;

void IRAM_ATTR registrarVibracao() {
  portENTER_CRITICAL_ISR(&muxVibracao);
  ++eventosVibracao;
  pulsoVibracao = true;
  portEXIT_CRITICAL_ISR(&muxVibracao);
}

const int PASSOS_POR_VOLTA = 200;
const int MICROPASSOS = 1;
const float RPM_MIN = 1.0;
const float RPM_MAX = 300.0;
const unsigned long RAMPA_MS = 50;
const unsigned long DEBOUNCE_MS = 50;

const float TEMP_MAX = 480.0;
const float SP_MAX = 450.0;
const unsigned long JANELA_MS = 1000;
const unsigned long AMOSTRA_MS = 250;

MAX6675 termopar(PIN_SCK, PIN_CS, PIN_SO);
Preferences prefs;

float kp = 8.0;
float ki = 0.05;
float kd = 40.0;
float setpoint = 300.0;
bool habilitado = false;

float temperatura = NAN;
float tempAnterior = NAN;
float saida = 0.0;
float integral = 0.0;
bool falha = false;

unsigned long inicioJanela = 0;
unsigned long ultimaAmostra = 0;

float rpmAlvo = 19.0;
float rpmAtual = 0.0;
bool sentidoHorario = true;
bool motorLigado = false;
unsigned long ultimaRampa = 0;
unsigned long ultimoPasso = 0;
unsigned long meioPeriodoUs = 1000000;
bool estadoPasso = false;

unsigned long contagemPecas = 0;
bool estadoSensorAnterior = HIGH;
unsigned long ultimaBorda = 0;

String buffer;

void releSet(bool ligado) {
  digitalWrite(PIN_RELE, (ligado == RELE_ATIVO_ALTO) ? HIGH : LOW);
}

void aplicarSentido(bool horario) {
  sentidoHorario = horario;
  digitalWrite(PIN_DIRECAO, horario ? HIGH : LOW);
}

void atualizarMeioPeriodo(float rpm) {
  float passosPorSeg = rpm * PASSOS_POR_VOLTA * MICROPASSOS / 60.0;
  meioPeriodoUs = (unsigned long)(500000.0 / passosPorSeg);
}

void carregar() {
  prefs.begin("pid", true);
  kp = prefs.getFloat("kp", kp);
  ki = prefs.getFloat("ki", ki);
  kd = prefs.getFloat("kd", kd);
  setpoint = prefs.getFloat("sp", setpoint);
  rpmAlvo = prefs.getFloat("rpm", rpmAlvo);
  sentidoHorario = prefs.getBool("sent", sentidoHorario);
  prefs.end();
}

void salvar() {
  prefs.begin("pid", false);
  prefs.putFloat("kp", kp);
  prefs.putFloat("ki", ki);
  prefs.putFloat("kd", kd);
  prefs.putFloat("sp", setpoint);
  prefs.putFloat("rpm", rpmAlvo);
  prefs.putBool("sent", sentidoHorario);
  prefs.end();
}

void enviarConfig() {
  Serial.printf("C,%.4f,%.4f,%.4f,%.1f\n", kp, ki, kd, setpoint);
  Serial.printf("M,%.1f,%d,%d\n", rpmAlvo, sentidoHorario ? 1 : 0, pararPorVibracao);
}

void enviarEstado() {
  bool rodando = motorLigado || rpmAtual > 0;
  Serial.printf("E,%.1f,%.1f,%d,%d\n", rpmAlvo, rpmAtual, sentidoHorario ? 1 : 0, rodando ? 1 : 0);
  Serial.printf("P,%lu\n", contagemPecas);
}

void enviarVibracao() {
  portENTER_CRITICAL(&muxVibracao);
  uint32_t eventos = eventosVibracao;
  bool pulso = pulsoVibracao;
  pulsoVibracao = false;
  portEXIT_CRITICAL(&muxVibracao);
  bool ativa = digitalRead(PIN_VIBRACAO) == NIVEL_VIBRACAO;
  bool detectada = ativa || pulso;
  if (detectada) {
    alarmeVibracao = true;
    if (pararPorVibracao) motorLigado = false;
  }
  Serial.printf("V,%lu,%d,%d,%d\n", (unsigned long)eventos, ativa, alarmeVibracao, detectada);
}

void calcularPID(float dt) {
  float erro = setpoint - temperatura;
  float p = kp * erro;
  float d = isnan(tempAnterior) ? 0.0 : -kd * (temperatura - tempAnterior) / dt;
  float novaIntegral = integral + ki * erro * dt;
  float u = p + novaIntegral + d;
  bool saturadoAlto = u > 100.0 && erro > 0;
  bool saturadoBaixo = u < 0.0 && erro < 0;
  if (!saturadoAlto && !saturadoBaixo) integral = constrain(novaIntegral, 0.0, 100.0);
  saida = constrain(p + integral + d, 0.0, 100.0);
  tempAnterior = temperatura;
}

void processarComando(String cmd) {
  cmd.trim();
  cmd.toUpperCase();
  int sep = cmd.indexOf(' ');
  String nome = sep > 0 ? cmd.substring(0, sep) : cmd;
  String argumento = sep > 0 ? cmd.substring(sep + 1) : "";
  float valor = argumento.toFloat();

  if (nome == "SP") setpoint = constrain(valor, 0.0, SP_MAX);
  else if (nome == "KP") kp = max(valor, 0.0f);
  else if (nome == "KI") { ki = max(valor, 0.0f); integral = 0.0; }
  else if (nome == "KD") kd = max(valor, 0.0f);
  else if (nome == "ON") { habilitado = true; integral = 0.0; tempAnterior = NAN; }
  else if (nome == "OFF") habilitado = false;
  else if (nome == "RPM") {
    if (valor < RPM_MIN || valor > RPM_MAX) {
      Serial.println("ERRO RPM fora de 1 a 300");
      return;
    }
    rpmAlvo = valor;
  }
  else if (nome == "SENT") {
    if (motorLigado || rpmAtual > 0) {
      Serial.println("ERRO pare a esteira antes de trocar o sentido");
      enviarConfig();
      return;
    }
    aplicarSentido(valor != 0);
  }
  else if (nome == "MOTOR") {
    if (argumento == "ON") motorLigado = true;
    else if (argumento == "OFF") motorLigado = false;
    else {
      Serial.println("ERRO use MOTOR ON ou MOTOR OFF");
      return;
    }
  }
  else if (nome == "ZERAR") contagemPecas = 0;
  else if (nome == "VIB_RESET") {
    portENTER_CRITICAL(&muxVibracao);
    eventosVibracao = 0;
    pulsoVibracao = false;
    portEXIT_CRITICAL(&muxVibracao);
    alarmeVibracao = false;
  }
  else if (nome == "VIB_PARAR" && (argumento == "0" || argumento == "1")) {
    pararPorVibracao = argumento == "1";
  }
  else if (nome == "GET") { enviarConfig(); enviarEstado(); return; }
  else { Serial.println("ERRO comando invalido"); return; }

  if (nome == "SP" || nome == "KP" || nome == "KI" || nome == "KD" || nome == "RPM" || nome == "SENT") salvar();
  enviarConfig();
}

void lerSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (buffer.length() > 0) processarComando(buffer);
      buffer = "";
    } else if (buffer.length() < 64) {
      buffer += c;
    }
  }
}

void atualizarMotor() {
  unsigned long agora = millis();
  if (agora - ultimaRampa >= RAMPA_MS) {
    ultimaRampa = agora;
    float alvo = motorLigado ? rpmAlvo : 0.0;
    if (rpmAtual < alvo) rpmAtual = min(rpmAtual + 1.0f, alvo);
    else if (rpmAtual > alvo) rpmAtual = max(rpmAtual - 1.0f, alvo);
    if (rpmAtual > 0) atualizarMeioPeriodo(rpmAtual);
  }

  if (rpmAtual <= 0) {
    digitalWrite(PIN_PASSO, LOW);
    estadoPasso = false;
    return;
  }

  unsigned long agoraUs = micros();
  if (agoraUs - ultimoPasso >= meioPeriodoUs) {
    ultimoPasso = agoraUs;
    estadoPasso = !estadoPasso;
    digitalWrite(PIN_PASSO, estadoPasso ? HIGH : LOW);
  }
}

void lerSensor() {
  bool estado = digitalRead(PIN_SENSOR);
  unsigned long agora = millis();
  if (estado != estadoSensorAnterior && agora - ultimaBorda > DEBOUNCE_MS) {
    if (estado == LOW) contagemPecas++;
    estadoSensorAnterior = estado;
    ultimaBorda = agora;
  }
}

void setup() {
  pinMode(PIN_RELE, OUTPUT);
  releSet(false);

  pinMode(PIN_PASSO, OUTPUT);
  pinMode(PIN_DIRECAO, OUTPUT);
  pinMode(PIN_ENABLE, OUTPUT);
  digitalWrite(PIN_PASSO, LOW);
  digitalWrite(PIN_ENABLE, LOW);

  pinMode(PIN_SENSOR, INPUT);
  estadoSensorAnterior = digitalRead(PIN_SENSOR);
  pinMode(PIN_VIBRACAO, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_VIBRACAO), registrarVibracao,
                  NIVEL_VIBRACAO == HIGH ? RISING : FALLING);

  Serial.begin(115200);
  carregar();
  aplicarSentido(sentidoHorario);
  atualizarMeioPeriodo(RPM_MIN);

  delay(500);
  ultimaAmostra = millis();
  inicioJanela = millis();
  ultimaRampa = millis();
  enviarConfig();
  enviarEstado();
}

void loop() {
  lerSerial();
  lerSensor();
  atualizarMotor();

  unsigned long agora = millis();
  if (agora - ultimaAmostra >= AMOSTRA_MS) {
    float dt = (agora - ultimaAmostra) / 1000.0;
    ultimaAmostra = agora;
    temperatura = termopar.readCelsius();
    falha = isnan(temperatura) || temperatura > TEMP_MAX;

    if (falha || !habilitado) {
      saida = 0.0;
      integral = 0.0;
      tempAnterior = temperatura;
    } else {
      calcularPID(dt);
    }

    Serial.printf("D,%lu,%.2f,%.1f,%.1f,%d,%d\n", agora, temperatura, setpoint, saida, habilitado, falha);
    enviarEstado();
    enviarVibracao();
  }

  while (agora - inicioJanela >= JANELA_MS) inicioJanela += JANELA_MS;
  bool ligar = habilitado && !falha && (agora - inicioJanela) < (unsigned long)(saida / 100.0 * JANELA_MS);
  releSet(ligar);
}
