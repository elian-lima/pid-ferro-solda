import csv
import math
import queue
import threading
import tkinter as tk
from collections import deque
from tkinter import ttk

import serial
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

REF_W = 1920
REF_H = 1080

POSICOES_VALORES = {
    "sv": (639, 475, 30),
    "sp": (639, 529, 30),
    "pcb": (1686, 536, 22),
    "rpm_sv": (1750, 767, 22),
    "rpm_sp": (1750, 843, 22),
}


class LeitorSerial(threading.Thread):
    def __init__(self, porta, baud, fila):
        super().__init__(daemon=True)
        self.ser = serial.Serial(porta, baud, timeout=1)
        self.fila = fila
        self.ativo = True

    def run(self):
        while self.ativo:
            try:
                linha = self.ser.readline().decode(errors="ignore").strip()
            except (serial.SerialException, TypeError):
                break
            if linha:
                self.fila.put(linha)

    def enviar(self, comando):
        self.ser.write((comando + "\n").encode())

    def fechar(self):
        self.ativo = False
        self.ser.close()


class TelaPainel(tk.Frame):
    AZUL = "#1758b8"
    FUNDO = "#f2f2f2"
    CORPO = "#f7eda0"
    BORDA = "#222222"
    METAL_ESCURO = "#6b7077"
    METAL_CLARO = "#c9d1da"
    METAL_SUAVE = "#e9ecef"
    CILINDRO = "#a9aeb4"
    CILINDRO_LUZ = "#d9dde2"
    VERMELHO = "#e0302a"
    AMARELO = "#f0c640"
    VERDE = "#15a05a"

    def __init__(self, master):
        super().__init__(master)
        self.valores = {"sv": "--", "sp": "--", "pcb": "0", "rpm_sv": "--", "rpm_sp": "--"}
        self.e = 1.0
        self.ox = 0.0
        self.oy = 0.0
        self.canvas = tk.Canvas(self, bg=self.FUNDO, highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", lambda evento: self._desenhar())

    def _calcular(self):
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w < 10 or h < 10:
            return False
        self.e = min(w / REF_W, h / REF_H)
        self.ox = (w - REF_W * self.e) / 2
        self.oy = (h - REF_H * self.e) / 2
        return True

    def _x(self, x):
        return self.ox + x * self.e

    def _y(self, y):
        return self.oy + y * self.e

    def _ret(self, x1, y1, x2, y2, **kw):
        return self.canvas.create_rectangle(self._x(x1), self._y(y1), self._x(x2), self._y(y2), **kw)

    def _pol(self, pontos, **kw):
        coords = []
        for x, y in pontos:
            coords.extend([self._x(x), self._y(y)])
        return self.canvas.create_polygon(*coords, **kw)

    def _txt(self, x, y, texto, tamanho, familia, cor, tags=()):
        return self.canvas.create_text(
            self._x(x), self._y(y), text=texto,
            font=(familia, max(6, int(tamanho * self.e)), "bold"),
            fill=cor, tags=tags,
        )

    def _desenhar(self):
        self.canvas.delete("all")
        if not self._calcular():
            return
        self._desenhar_estrutura()
        self._desenhar_valores()

    def _desenhar_estrutura(self):
        self._ret(114, 561, 1839, 588, fill=self.METAL_ESCURO, outline=self.BORDA)
        self._ret(114, 588, 1839, 906, fill=self.CORPO, outline=self.BORDA)
        self._ret(114, 906, 1839, 932, fill=self.METAL_CLARO, outline=self.BORDA)

        self._pol(
            [(425, 561), (425, 382), (511, 296), (1683, 296), (1768, 382), (1768, 561)],
            fill=self.CORPO, outline=self.BORDA,
        )

        for x in (553, 1453):
            self._ret(x, 252, x + 110, 296, fill=self.CILINDRO, outline=self.BORDA)
            self._ret(x + 12, 258, x + 60, 290, fill=self.CILINDRO_LUZ, outline="")

        self._ret(1640, 203, 1648, 296, fill=self.METAL_CLARO, outline=self.BORDA)
        self._ret(1628, 289, 1660, 296, fill=self.METAL_CLARO, outline=self.BORDA)
        self._ret(1628, 103, 1660, 110, fill=self.METAL_CLARO, outline=self.BORDA)
        self._ret(1628, 110, 1660, 141, fill=self.VERMELHO, outline=self.BORDA)
        self._ret(1628, 141, 1660, 172, fill=self.AMARELO, outline=self.BORDA)
        self._ret(1628, 172, 1660, 203, fill=self.VERDE, outline=self.BORDA)

        self._ret(303, 396, 407, 478, fill=self.METAL_SUAVE, outline=self.BORDA)
        self._ret(307, 400, 403, 474, fill="#ffffff", outline="")
        self._ret(314, 438, 396, 455, fill=self.CORPO, outline=self.BORDA)
        for i in range(6):
            self._ret(336 + i * 9, 432, 342 + i * 9, 442, fill="#ffffff", outline=self.BORDA)
        self._ret(343, 478, 367, 489, fill=self.METAL_CLARO, outline=self.BORDA)
        self._ret(321, 489, 389, 494, fill=self.METAL_CLARO, outline=self.BORDA)
        self._ret(298, 494, 424, 501, fill=self.METAL_SUAVE, outline=self.BORDA)
        self._ret(371, 501, 424, 515, fill=self.METAL_SUAVE, outline=self.BORDA)
        self._ret(375, 515, 399, 561, fill=self.METAL_SUAVE, outline=self.BORDA)

        self._ret(553, 442, 724, 558, fill="#ffffff", outline=self.BORDA)
        self._ret(562, 451, 715, 499, fill="#ffffff", outline=self.BORDA)
        self._ret(562, 505, 715, 553, fill="#ffffff", outline=self.BORDA)

        self._ret(1636, 508, 1737, 561, fill="#ffffff", outline=self.BORDA)
        self._ret(1671, 731, 1829, 799, fill="#ffffff", outline=self.BORDA)
        self._ret(1671, 807, 1829, 875, fill="#ffffff", outline=self.BORDA)

        self._txt(523, 470, "SV", 26, "Segoe UI", self.AZUL)
        self._txt(523, 523, "SP", 26, "Segoe UI", self.AZUL)
        self._txt(755, 473, "°C", 26, "Segoe UI", self.AZUL)
        self._txt(755, 527, "°C", 26, "Segoe UI", self.AZUL)

        self._txt(1686, 490, "PCB", 26, "Segoe UI", self.AZUL)
        self._txt(1750, 695, "Conveyor", 26, "Segoe UI", self.AZUL)
        self._txt(1640, 763, "SV", 26, "Segoe UI", self.AZUL)
        self._txt(1640, 839, "SP", 26, "Segoe UI", self.AZUL)

    def _desenhar_valores(self):
        self.canvas.delete("valor")
        if not self._calcular():
            return
        for chave, (x, y, tamanho) in POSICOES_VALORES.items():
            self._txt(x, y, self.valores[chave], tamanho, "Consolas", "black", tags=("valor",))

    def atualizar(self, temp, falha):
        self.valores["sv"] = "FALHA" if falha else f"{temp:.1f}"
        self._desenhar_valores()

    def definir_sp(self, sp):
        self.valores["sp"] = f"{sp:.1f}"
        self._desenhar_valores()

    def atualizar_esteira(self, rpm_alvo, rpm_atual):
        self.valores["rpm_sp"] = f"{rpm_alvo:.0f}"
        self.valores["rpm_sv"] = f"{rpm_atual:.0f}"
        self._desenhar_valores()

    def atualizar_contagem(self, n):
        self.valores["pcb"] = str(n)
        self._desenhar_valores()


class App:
    def __init__(self, raiz, porta, baud, arquivo_csv, janela_s, tolerancia):
        self.raiz = raiz
        self.janela_s = janela_s
        self.tolerancia = tolerancia
        self.fila = queue.Queue()
        self.serial = LeitorSerial(porta, baud, self.fila)
        self.serial.start()

        self.t, self.temp, self.sp = deque(), deque(), deque()
        self.t0 = None
        self.inicio_ensaio = None
        self.tempo_subida = None
        self.temp_max = -math.inf
        self.tv = deque()
        self.vib = deque()
        self.preench = None

        self.arq = open(arquivo_csv, "w", newline="")
        self.csv = csv.writer(self.arq)
        self.csv.writerow(["t_s", "temperatura_C", "setpoint_C", "saida_pct", "habilitado", "falha"])

        self._montar_interface()
        raiz.protocol("WM_DELETE_WINDOW", self.sair)
        raiz.after(2000, lambda: self.serial.enviar("GET"))
        raiz.after(200, self.atualizar)

    def _criar_info(self, frame, linha, nomes):
        for i, nome in enumerate(nomes):
            ttk.Label(frame, text=nome + ":").grid(row=linha + i, column=0, sticky="w", pady=2)
            var = tk.StringVar(value="-")
            ttk.Label(frame, textvariable=var, font=("TkDefaultFont", 10, "bold")).grid(row=linha + i, column=1, columnspan=2, sticky="w")
            self.info[nome] = var

    def _montar_interface(self):
        self.raiz.title("Controle PID - Ferro de Solda")
        painel = ttk.Frame(self.raiz, padding=10)
        painel.pack(side=tk.LEFT, fill=tk.Y)

        self.info = {}

        forno = ttk.LabelFrame(painel, text="Forno", padding=8)
        forno.pack(fill=tk.X)

        self.campos = {}
        for i, (rotulo, cmd) in enumerate([("Setpoint (°C)", "SP"), ("Kp", "KP"), ("Ki", "KI"), ("Kd", "KD")]):
            ttk.Label(forno, text=rotulo).grid(row=i, column=0, sticky="w", pady=3)
            var = tk.StringVar()
            ttk.Entry(forno, textvariable=var, width=10).grid(row=i, column=1, pady=3)
            ttk.Button(forno, text="Enviar", command=lambda c=cmd, v=var: self.enviar_valor(c, v)).grid(row=i, column=2, padx=4)
            self.campos[cmd] = var

        ttk.Button(forno, text="Enviar todos", command=self.enviar_todos).grid(row=4, column=0, columnspan=3, sticky="ew", pady=(8, 2))
        ttk.Button(forno, text="LIGAR", command=self.ligar).grid(row=5, column=0, columnspan=3, sticky="ew", pady=2)
        ttk.Button(forno, text="DESLIGAR", command=lambda: self.serial.enviar("OFF")).grid(row=6, column=0, columnspan=3, sticky="ew", pady=2)

        self._criar_info(forno, 7, ["Temperatura", "Setpoint", "Saída", "Estado", "Tempo até SP", "Sobressinal"])

        esteira = ttk.LabelFrame(painel, text="Esteira", padding=8)
        esteira.pack(fill=tk.X, pady=(10, 0))

        ttk.Label(esteira, text="RPM").grid(row=0, column=0, sticky="w", pady=3)
        self.rpm_var = tk.StringVar()
        ttk.Entry(esteira, textvariable=self.rpm_var, width=10).grid(row=0, column=1, pady=3)
        ttk.Button(esteira, text="Enviar", command=self.enviar_rpm).grid(row=0, column=2, padx=4)

        ttk.Label(esteira, text="Sentido").grid(row=1, column=0, sticky="nw", pady=3)
        self.sentido_var = tk.IntVar(value=1)
        opcoes = ttk.Frame(esteira)
        opcoes.grid(row=1, column=1, sticky="w", pady=3)
        ttk.Radiobutton(opcoes, text="Horário", variable=self.sentido_var, value=1).pack(anchor="w")
        ttk.Radiobutton(opcoes, text="Anti-horário", variable=self.sentido_var, value=0).pack(anchor="w")
        ttk.Button(esteira, text="Enviar", command=self.enviar_sentido).grid(row=1, column=2, padx=4, sticky="n")

        ttk.Button(esteira, text="INICIAR", command=lambda: self.serial.enviar("MOTOR ON")).grid(row=2, column=0, columnspan=3, sticky="ew", pady=(8, 2))
        ttk.Button(esteira, text="PARAR", command=lambda: self.serial.enviar("MOTOR OFF")).grid(row=3, column=0, columnspan=3, sticky="ew", pady=2)
        ttk.Button(esteira, text="Zerar contador PCB", command=lambda: self.serial.enviar("ZERAR")).grid(row=4, column=0, columnspan=3, sticky="ew", pady=2)

        self._criar_info(esteira, 5, ["RPM lido", "Sentido", "Estado esteira", "Contagem PCB"])

        vibracao = ttk.LabelFrame(painel, text="Sensor de vibração", padding=8)
        vibracao.pack(fill=tk.X, pady=(10, 0))

        self.vib_var = tk.IntVar(value=0)
        ttk.Checkbutton(
            vibracao, text="Parar esteira ao detectar vibração", variable=self.vib_var,
            command=lambda: self.serial.enviar(f"VIB_PARAR {self.vib_var.get()}"),
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=2)
        ttk.Button(vibracao, text="Reset alarme e contagem", command=lambda: self.serial.enviar("VIB_RESET")).grid(row=1, column=0, columnspan=3, sticky="ew", pady=(6, 2))

        self._criar_info(vibracao, 2, ["Vibração", "Eventos de vibração", "Alarme vibração"])

        self.status = tk.StringVar()
        ttk.Label(painel, textvariable=self.status, foreground="gray", wraplength=240).pack(anchor="w", pady=(10, 0))

        self.notebook = ttk.Notebook(self.raiz)
        self.notebook.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(0, 6), pady=6)

        aba_graficos = ttk.Frame(self.notebook)
        self.tela = TelaPainel(self.notebook)
        self.notebook.add(aba_graficos, text="Gráficos")
        self.notebook.add(self.tela, text="Painel")

        fig = Figure(figsize=(9, 6), dpi=100)
        gs = fig.add_gridspec(2, 1, height_ratios=[3, 1], hspace=0.08)
        self.ax = fig.add_subplot(gs[0])
        self.ax_vib = fig.add_subplot(gs[1], sharex=self.ax)

        self.l_temp, = self.ax.plot([], [], label="Temperatura", linewidth=1.8)
        self.l_sp, = self.ax.plot([], [], "--", label="Setpoint", linewidth=1.5)
        self.ax.set_ylabel("Temperatura (°C)")
        self.ax.legend(loc="lower right")
        self.ax.grid(True, alpha=0.3)
        self.ax.tick_params(labelbottom=False)

        self.l_vib, = self.ax_vib.step([], [], where="post", color="tab:red", linewidth=1.5, label="Vibração acima do limiar")
        self.ax_vib.set_ylabel("Vibração")
        self.ax_vib.set_xlabel("Tempo (s)")
        self.ax_vib.set_yticks([0, 1])
        self.ax_vib.set_yticklabels(["Não", "Sim"])
        self.ax_vib.set_ylim(-0.2, 1.4)
        self.ax_vib.legend(loc="upper left")
        self.ax_vib.grid(True, alpha=0.3)

        fig.tight_layout()

        self.canvas = FigureCanvasTkAgg(fig, master=aba_graficos)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def enviar_valor(self, cmd, var):
        try:
            valor = float(var.get().replace(",", "."))
        except ValueError:
            self.status.set(f"Valor inválido para {cmd}")
            return
        self.serial.enviar(f"{cmd} {valor}")

    def enviar_todos(self):
        for cmd, var in self.campos.items():
            self.enviar_valor(cmd, var)

    def enviar_rpm(self):
        try:
            valor = float(self.rpm_var.get().replace(",", "."))
        except ValueError:
            self.status.set("RPM inválido")
            return
        self.serial.enviar(f"RPM {valor}")

    def enviar_sentido(self):
        self.serial.enviar(f"SENT {self.sentido_var.get()}")

    def ligar(self):
        self.inicio_ensaio = self.t[-1] if self.t else 0.0
        self.tempo_subida = None
        self.temp_max = -math.inf
        self.serial.enviar("ON")

    def _processar_dados(self, partes):
        ms, temp, sp, out, hab, falha = int(partes[1]), float(partes[2]), float(partes[3]), float(partes[4]), int(partes[5]), int(partes[6])
        if self.t0 is None:
            self.t0 = ms
        t = (ms - self.t0) / 1000.0
        self.t.append(t)
        self.temp.append(temp)
        self.sp.append(sp)
        self.csv.writerow([f"{t:.2f}", temp, sp, out, hab, falha])

        while self.t and self.t[0] < t - self.janela_s:
            self.t.popleft()
            self.temp.popleft()
            self.sp.popleft()

        if hab and self.inicio_ensaio is not None and not math.isnan(temp):
            if self.tempo_subida is None and abs(temp - sp) <= self.tolerancia:
                self.tempo_subida = t - self.inicio_ensaio
            if self.tempo_subida is not None:
                self.temp_max = max(self.temp_max, temp)

        self.info["Temperatura"].set("FALHA" if falha else f"{temp:.1f} °C")
        self.info["Setpoint"].set(f"{sp:.1f} °C")
        self.info["Saída"].set(f"{out:.0f} %")
        self.info["Estado"].set("FALHA SENSOR" if falha else ("LIGADO" if hab else "DESLIGADO"))
        self.info["Tempo até SP"].set(f"{self.tempo_subida:.1f} s" if self.tempo_subida is not None else "-")
        self.info["Sobressinal"].set(f"{max(self.temp_max - sp, 0):.1f} °C" if self.temp_max > -math.inf else "-")

        self.tela.atualizar(temp, falha)
        self.tela.definir_sp(sp)

    def _processar_config(self, partes):
        for cmd, valor in zip(["KP", "KI", "KD", "SP"], partes[1:]):
            self.campos[cmd].set(valor)
        self.status.set(f"Config: Kp={partes[1]} Ki={partes[2]} Kd={partes[3]} SP={partes[4]}")
        self.tela.definir_sp(float(partes[4]))

    def _processar_motor(self, partes):
        self.rpm_var.set(partes[1])
        self.sentido_var.set(int(partes[2]))
        self.vib_var.set(int(partes[3]))

    def _processar_esteira(self, partes):
        rpm_alvo, rpm_atual = float(partes[1]), float(partes[2])
        sentido, rodando = int(partes[3]), int(partes[4])
        self.tela.atualizar_esteira(rpm_alvo, rpm_atual)
        self.info["RPM lido"].set(f"{rpm_atual:.0f} RPM")
        self.info["Sentido"].set("Horário" if sentido else "Anti-horário")
        self.info["Estado esteira"].set("LIGADA" if rodando else "PARADA")

    def _processar_contagem(self, partes):
        n = int(partes[1])
        self.tela.atualizar_contagem(n)
        self.info["Contagem PCB"].set(str(n))

    def _processar_vibracao(self, partes):
        eventos, ativa, alarme, detectada = int(partes[1]), int(partes[2]), int(partes[3]), int(partes[4])
        t_agora = self.t[-1] if self.t else 0.0
        self.tv.append(t_agora)
        self.vib.append(detectada)

        corte = t_agora - self.janela_s
        while self.tv and self.tv[0] < corte:
            self.tv.popleft()
            self.vib.popleft()

        self.info["Eventos de vibração"].set(str(eventos))
        self.info["Vibração"].set("ATIVA" if ativa else "Inativa")
        self.info["Alarme vibração"].set("ATIVO" if alarme else "Normal")

    def atualizar(self):
        novo = False
        while not self.fila.empty():
            partes = self.fila.get_nowait().split(",")
            try:
                tipo = partes[0]
                if tipo == "D" and len(partes) == 7:
                    self._processar_dados(partes)
                    novo = True
                elif tipo == "C" and len(partes) == 5:
                    self._processar_config(partes)
                elif tipo == "M" and len(partes) == 4:
                    self._processar_motor(partes)
                elif tipo == "E" and len(partes) == 5:
                    self._processar_esteira(partes)
                elif tipo == "P" and len(partes) == 2:
                    self._processar_contagem(partes)
                elif tipo == "V" and len(partes) == 5:
                    self._processar_vibracao(partes)
                else:
                    self.status.set(",".join(partes))
            except ValueError:
                pass
        if novo:
            self._redesenhar()
        self.raiz.after(200, self.atualizar)

    def _redesenhar(self):
        self.l_temp.set_data(self.t, self.temp)
        self.l_sp.set_data(self.t, self.sp)
        t_fim = self.t[-1]
        self.ax.set_xlim(max(0, t_fim - self.janela_s), max(t_fim, 10))
        validos = [v for v in list(self.temp) + list(self.sp) if not math.isnan(v)]
        if validos:
            self.ax.set_ylim(min(validos) - 10, max(validos) + 20)

        self.l_vib.set_data(list(self.tv), list(self.vib))
        if self.preench is not None:
            self.preench.remove()
        self.preench = self.ax_vib.fill_between(list(self.tv), 0, list(self.vib), step="post", color="tab:red", alpha=0.3)
        self.canvas.draw_idle()

    def sair(self):
        try:
            self.serial.enviar("OFF")
            self.serial.enviar("MOTOR OFF")
        except serial.SerialException:
            pass
        self.serial.fechar()
        self.arq.close()
        self.raiz.destroy()


if __name__ == "__main__":
    PORTA = "COM11"
    BAUD = 115200
    ARQUIVO_CSV = "ensaio_pid.csv"
    JANELA_GRAFICO_S = 600
    TOLERANCIA_SP_C = 2.0

    raiz = tk.Tk()
    App(raiz, PORTA, BAUD, ARQUIVO_CSV, JANELA_GRAFICO_S, TOLERANCIA_SP_C)
    raiz.mainloop()