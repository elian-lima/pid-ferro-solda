"""Gera ou instala fonte, pontos, lista e representacao grafica nativa do ScadaBR."""
import argparse
import html
import json
from datetime import datetime
from pathlib import Path
from firmware_contract import firmware_contract

ROOT = Path(__file__).resolve().parent
SOURCE = 'DS_PID_FERRO'
VIEW = 'GV_PID_FERRO'
VIB_SOURCE = 'DS_PID_VIBRACAO'
DEFINITIONS = [
    ('TEMP', 'Temperatura', 0, ' °C', False),
    ('SP', 'Setpoint', 2, ' °C', True),
    ('OUT', 'Saida PID', 4, ' %', False),
    ('KP', 'Kp', 6, '', True), ('KI', 'Ki', 8, '', True), ('KD', 'Kd', 10, '', True),
    ('RPM_SP', 'RPM alvo', 12, ' RPM', True),
    ('RPM_CALC', 'RPM calculada', 14, ' RPM', False),
    ('PECAS', 'Contador de pecas', 16, '', False),
    ('TEMPO', 'Tempo de execucao', 18, ' s', False),
    ('HEAT', 'Aquecimento habilitado', 0, ('Desligado', 'Habilitado'), True),
    ('MOTOR', 'Esteira', 1, ('Parada', 'Em movimento'), True),
    ('SENT', 'Sentido', 2, ('Anti-horario', 'Horario'), True),
    ('FALHA', 'Falha do termopar', 3, ('Normal', 'FALHA'), False),
    ('ONLINE', 'Comunicacao ESP32', 4, ('Desconectado', 'Conectado'), False),
    ('ZERAR', 'Zerar contador', 5, ('Pronto', 'Zerar'), True),
    ('ERRO', 'Comando rejeitado', 6, ('Normal', 'Verificar comando'), False),
]
VIB_DEFINITIONS = [
    ('VIB', 'Vibracao detectada', 0, ' (0/1)', False),
    ('VIB_EVENTOS', 'Eventos de vibracao', 1, '', False),
    ('VIB_ATIVA', 'Vibracao ativa', 1, ('Inativa', 'Ativa'), False),
    ('VIB_ALARME', 'Alarme de vibracao', 2, ('Normal', 'ALARME'), False),
]


def xid(key):
    return 'DP_PID_' + key


def point(definition):
    key, name, offset, suffix, writable = definition
    binary = isinstance(suffix, tuple)
    data_type = 'BINARY' if binary else 'FOUR_BYTE_INT_UNSIGNED' if key in ('PECAS', 'TEMPO') else 'FOUR_BYTE_FLOAT'
    locator = dict(range='COIL_STATUS' if binary else 'HOLDING_REGISTER', modbusDataType=data_type,
                   slaveId=1, offset=offset, bit=0, registerCount=1 if binary else 2,
                   slaveMonitor=False, socketMonitor=False, settableOverride=writable,
                   multiplier=0.001 if key == 'TEMPO' else 1, additive=0)
    if binary:
        renderer = dict(type='BINARY', zeroLabel=suffix[0], oneLabel=suffix[1],
                        zeroColour='#64748b', oneColour='#dc2626' if key in ('FALHA', 'ERRO') else '#047857')
    else:
        fmt = '0.0000' if key in ('KP', 'KI', 'KD') else '0' if key == 'PECAS' else '0.0'
        renderer = dict(type='ANALOG', format=fmt, suffix=suffix)
    result = dict(xid=xid(key), name=name, deviceName='PID - ESP32', dataSourceXid=SOURCE,
                  enabled=True, loggingType='ON_CHANGE', tolerance=0, purgeType='DAYS', purgePeriod=30,
                  defaultCacheSize=30, pointLocator=locator, textRenderer=renderer)
    if key not in ('ZERAR', 'ONLINE', 'ERRO'):
        result['chartRenderer'] = dict(type='IMAGE', timePeriodType='MINUTES', numberOfPeriods=10)
    if key == 'TEMP':
        result['chartColour'] = '#e26128'
    elif key == 'SP':
        result['chartColour'] = '#2474c5'
    return result


def vibration_point(definition):
    result = point(definition)
    result['dataSourceXid'] = VIB_SOURCE
    key = definition[0]
    if key == 'VIB':
        result['pointLocator']['modbusDataType'] = 'TWO_BYTE_INT_UNSIGNED'
        result['pointLocator']['registerCount'] = 1
        result['textRenderer']['format'] = '0'
        result['chartColour'] = '#dc2626'
        # Manter a linha em zero mesmo sem transicoes do sensor.
        result['loggingType'] = 'ALL'
        result['purgePeriod'] = 7
    elif key == 'VIB_EVENTOS':
        result['pointLocator']['modbusDataType'] = 'FOUR_BYTE_INT_UNSIGNED'
        result['textRenderer']['format'] = '0'
    elif key == 'VIB_ALARME':
        result['textRenderer']['oneColour'] = '#dc2626'
    return result


def layout():
    # Fundo vetorial, sem imagens externas e sem numeros de processo simulados.
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="1460" viewBox="0 0 1280 1460" role="img" aria-label="Painel PID do ferro de solda">',
           '<style>text{font-family:Segoe UI,Arial,sans-serif;fill:#1e293b}.label{font-size:14px;fill:#64748b}.title{font-size:17px;font-weight:700;letter-spacing:1px}.small{font-size:12px;fill:#64748b}</style>',
           '<rect width="1280" height="1460" fill="#f1f5f9"/>',
           '<rect width="1280" height="100" rx="8" fill="#122b40"/>',
           '<text x="30" y="43" style="fill:white;font-size:27px;font-weight:700">PID / FERRO DE SOLDA</text>',
           '<text x="31" y="74" style="fill:#c5d8e8;font-size:14px">FW v2 · ESP32 · CONTROLE TÉRMICO · ESTEIRA · CONTAGEM DE PEÇAS</text>',
           '<text x="1000" y="30" style="fill:#c5d8e8;font-size:12px">COMUNICAÇÃO ESP32</text>']
    for x, y, w, h in ((24, 124, 340, 466), (384, 124, 872, 466), (24, 614, 340, 414), (384, 614, 872, 414),
                       (24, 1052, 340, 384), (384, 1052, 872, 384)):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="white" stroke="#dce4ed"/>')
    labels = [(46, 158, 'CONTROLE TÉRMICO', 'title'), (46, 189, 'TEMPERATURA MEDIDA', 'label'),
              (46, 290, 'Setpoint', 'label'), (46, 346, 'Kp', 'label'), (46, 389, 'Ki', 'label'),
              (46, 432, 'Kd', 'label'), (46, 489, 'Aquecimento', 'label'), (46, 540, 'Termopar', 'label'),
              (412, 158, 'PROCESSO', 'title'), (412, 189, 'Termopar K / MAX6675 · SSR · motor de passo', 'small'),
              (660, 261, 'CÂMARA DE AQUECIMENTO', 'title'),
              (464, 504, 'Saída do PID', 'label'), (896, 504, 'Comando', 'label'),
              (412, 561, 'O PID permanece no ESP32. A supervisão envia parâmetros e comandos.', 'small'),
              (46, 650, 'ESTEIRA E PRODUÇÃO', 'title'), (46, 701, 'RPM alvo', 'label'),
              (46, 751, 'RPM calculada', 'label'), (46, 801, 'Esteira', 'label'),
              (46, 851, 'Sentido', 'label'), (46, 907, 'Peças', 'label'), (46, 962, 'Contador', 'label'),
              (46, 1002, 'RPM calculada pelo firmware; sem tacômetro.', 'small'),
              (412, 650, 'TEMPERATURA E SETPOINT / 10 MIN', 'title'),
              (46, 1090, 'SENSOR DE VIBRAÇÃO', 'title'),
              (46, 1135, 'Detectada (0 / 1)', 'label'),
              (46, 1195, 'Eventos', 'label'),
              (46, 1255, 'Estado ativo', 'label'),
              (46, 1315, 'Alarme', 'label'),
              (46, 1372, '0 = normal · 1 = acima do limiar', 'small'),
              (46, 1400, 'Pacote V da ESP32 · somente leitura', 'small'),
              (412, 1090, 'VIBRAÇÃO / ÚLTIMOS 10 MIN', 'title')]
    for x, y, value, cls in labels:
        svg.append(f'<text x="{x}" y="{y}" class="{cls}">{html.escape(value)}</text>')
    svg.extend(['<path d="M610 392 V268 L655 226 H1094 L1134 268 V392 Z" fill="#fff0cb" stroke="#a27f43" stroke-width="2"/>',
                '<rect x="1045" y="202" width="52" height="24" rx="4" fill="#a8b5c4"/>',
                '<rect x="695" y="277" width="345" height="75" rx="6" fill="#fff" stroke="#dfc785"/>',
                '<rect x="437" y="392" width="763" height="21" rx="5" fill="#64748b"/>',
                '<rect x="437" y="413" width="763" height="38" rx="5" fill="#dce4ed"/>',
                '<rect x="455" y="450" width="17" height="25" fill="#64748b"/><rect x="1165" y="450" width="17" height="25" fill="#64748b"/>'])
    for x in range(467, 1190, 46):
        svg.append(f'<circle cx="{x}" cy="431" r="12" fill="#f8fafc" stroke="#94a3b8"/>')
    for x in (484, 565, 1050, 1133):
        svg.append(f'<rect x="{x}" y="375" width="48" height="15" rx="2" fill="#168764"/><path d="M{x+7} 378h34m-34 5h34" stroke="#afd2a1"/>')
    svg.append('<text x="660" y="261" class="title">CÂMARA DE AQUECIMENTO</text><text x="714" y="302" class="label">SV</text><text x="714" y="336" class="label">SP</text></svg>')
    return ''.join(svg)


POSITIONS = {
    'ONLINE': (1000, 44, 18), 'TEMP': (46, 203, 38), 'SP': (166, 268, 24),
    'KP': (166, 327, 21), 'KI': (166, 370, 21), 'KD': (166, 413, 21),
    'HEAT': (166, 468, 17), 'FALHA': (166, 519, 17),
    'OUT': (563, 482, 23), 'ERRO': (985, 485, 15),
    'RPM_SP': (191, 680, 20), 'RPM_CALC': (191, 730, 20),
    'MOTOR': (166, 780, 16), 'SENT': (166, 830, 16),
    'PECAS': (191, 879, 26), 'ZERAR': (166, 941, 16),
    'VIB': (225, 1111, 24), 'VIB_EVENTOS': (191, 1172, 24),
    'VIB_ATIVA': (191, 1234, 17), 'VIB_ALARME': (191, 1294, 17),
}


def build_config():
    source = dict(xid=SOURCE, type='MODBUS_IP', name='PID Ferro - FW v2 (ESP32)', enabled=True,
                  host='127.0.0.1', port=5021, transportType='TCP', encapsulated=False,
                  createSocketMonitorPoint=False, updatePeriodType='SECONDS', updatePeriods=1,
                  timeout=2000, retries=1, quantize=False, contiguousBatches=True,
                  createSlaveMonitorPoints=False, maxReadBitCount=1,
                  maxReadRegisterCount=2, maxWriteRegisterCount=2)
    vibration_source = dict(source, xid=VIB_SOURCE, name='PID - Vibracao ESP32', port=5023,
                            updatePeriodType='MILLISECONDS', updatePeriods=250)
    points = [point(definition) for definition in DEFINITIONS] + [vibration_point(d) for d in VIB_DEFINITIONS]
    components = [dict(type='HTML', x=0, y=0, content=layout())]
    writable_keys = {definition[0] for definition in DEFINITIONS if definition[4]}
    vibration_components = []
    for key, (x, y, size) in POSITIONS.items():
        target = vibration_components if key.startswith('VIB') else components
        target.append(dict(type='SIMPLE', x=x, y=y, dataPointXid=xid(key),
                               nameOverride='', displayPointName=False, displayControls=True,
                               settableOverride=key in writable_keys,
                               bkgdColorOverride='', styleAttribute=f'font:600 {size}px Segoe UI,Arial,sans-serif;color:#1e293b;white-space:nowrap;'))
    for key, x, y, size in (('TEMP', 760, 279, 25), ('SP', 760, 315, 20)):
        components.append(dict(type='SIMPLE', x=x, y=y, dataPointXid=xid(key),
                               nameOverride='', displayPointName=False, displayControls=False,
                               settableOverride=False, bkgdColorOverride='',
                               styleAttribute=f'font:600 {size}px Segoe UI,Arial,sans-serif;color:#1e293b;white-space:nowrap;'))
    components.append(dict(type='IMAGE_CHART', name='Temperatura e setpoint', x=410, y=675,
                           width=815, height=310, durationType='MINUTES', durationPeriods=10,
                           children={'point1': xid('TEMP'), 'point2': xid('SP')}))
    # Manter os indices usados pelo ScadaBR para atualizar o painel original.
    components.extend(vibration_components)
    components.append(dict(type='IMAGE_CHART', name='Vibracao detectada (0 normal, 1 acima do limiar)',
                           x=410, y=1110, width=815, height=300,
                           durationType='MINUTES', durationPeriods=10, children={'point1': xid('VIB')}))
    view = dict(xid=VIEW, name='PID - Ferro de solda FW v2', user='admin',
                backgroundFilename='', anonymousAccess='NONE', sharingUsers=[], viewComponents=components)
    watch = dict(xid='WL_PID_FERRO', user='admin', name='PID - FW v2',
                 dataPoints=[p['xid'] for p in points], sharingUsers=[])
    return dict(dataSources=[source, vibration_source], dataPoints=points, watchLists=[watch], graphicalViews=[view])


def write_preview(config):
    overlays = []
    by_key = {definition[0]: definition for definition in DEFINITIONS + VIB_DEFINITIONS}
    for key, (x, y, size) in POSITIONS.items():
        writable = by_key[key][4]
        text = 'Desconectado' if key == 'ONLINE' else 'Pronto' if key == 'ZERAR' else '—'
        suffix = ' <span style="font-size:12px;color:#94a3b8">✎</span>' if writable else ''
        overlays.append(f'<div style="position:absolute;left:{x}px;top:{y}px;font:600 {size}px Segoe UI,Arial;color:#64748b">{text}{suffix}</div>')
    for x, y, size in ((760, 279, 25), (760, 315, 20)):
        overlays.append(f'<div style="position:absolute;left:{x}px;top:{y}px;font:600 {size}px Segoe UI,Arial;color:#64748b">—</div>')
    chart = '<div style="position:absolute;left:410px;top:675px;width:815px;height:310px;background:repeating-linear-gradient(0deg,#fff,#fff 60px,#e8edf3 61px),repeating-linear-gradient(90deg,transparent,transparent 100px,#e8edf3 101px);border:1px solid #dce4ed;display:flex;align-items:center;justify-content:center;color:#64748b;font:16px Segoe UI">Aguardando medições reais do ESP32</div>'
    vibration_chart = '<div style="position:absolute;left:410px;top:1110px;width:815px;height:300px;border:1px solid #dce4ed;background:white;display:flex;align-items:center;justify-content:center;color:#64748b;font:16px Segoe UI">Aguardando pacotes V reais · 0 = normal / 1 = acima do limiar</div>'
    document = '<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Prévia do ScadaBR — PID Ferro</title><body style="margin:0;background:#e2e8f0"><p style="margin:12px 24px;font:14px Segoe UI;color:#475569">PRÉVIA DO LAYOUT · Indicadores sem conexão · Os controles são habilitados na representação nativa do ScadaBR</p><main style="position:relative;width:1280px;height:1460px;margin:0 auto">' + layout() + ''.join(overlays) + chart + vibration_chart + '</main></body></html>'
    (ROOT / 'preview.html').write_text(document, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gerar', action='store_true', help='Gera arquivos e previa, sem acessar o ScadaBR')
    args = parser.parse_args()
    contract = firmware_contract()
    (ROOT / 'firmware-selecionado.json').write_text(json.dumps(contract, ensure_ascii=False, indent=2), encoding='utf-8')
    config = build_config()
    (ROOT / 'scadabr-pid.json').write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding='utf-8')
    write_preview(config)
    if args.gerar:
        print('Importacao e previa geradas:', ROOT)
        return
    from scada_api import ScadaApi
    api = ScadaApi()
    before = api.export()
    backups = ROOT / 'backups'
    backups.mkdir(exist_ok=True)
    (backups / ('scada-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '.json')).write_text(
        json.dumps(before, ensure_ascii=False, indent=2), encoding='utf-8')
    data = {key: value for key, value in config.items() if key != 'graphicalViews'}
    print(api.import_config(data))
    after = api.export()
    actual = {point['xid']: point for point in after.get('dataPoints', [])}
    for expected in config['dataPoints']:
        if expected['xid'] not in actual:
            raise RuntimeError('Ponto nao importado: ' + expected['xid'])
        locator = actual[expected['xid']]['pointLocator']
        for field in ('offset', 'range', 'modbusDataType', 'settableOverride', 'multiplier'):
            if locator[field] != expected['pointLocator'][field]:
                raise RuntimeError('Configuracao divergente no ponto: ' + expected['xid'])
    print(api.import_config({'graphicalViews': config['graphicalViews']}))
    after = api.export()
    views = [view for view in after.get('graphicalViews', []) if view['xid'] == VIEW]
    if len(views) != 1 or len(views[0]['viewComponents']) != len(config['graphicalViews'][0]['viewComponents']):
        raise RuntimeError('A representacao grafica precisa de verificacao.')
    (ROOT / 'configuracao-instalada.json').write_text(json.dumps(after, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Fontes, {len(config["dataPoints"])} pontos, lista e representacao grafica instalados. Abra:', api.base + 'views.shtm?viewId=1')


if __name__ == '__main__':
    main()
