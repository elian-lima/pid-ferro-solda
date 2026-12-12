"""Gera o bloco Ladder do forno em PLCopen XML 2.0."""
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET


INPUTS = (
    "xPartida", "xParada", "xRearme", "xPresenca", "xZerar", "xFalhaAtiva",
    "xAbaixoLigar", "xAcimaDesligar", "xFaixaEsteira", "xInicializando",
)
OUTPUTS = ("xOperando", "xAlarme", "xAquecimento", "xEsteira", "xContarPlaca", "xLimparContagem")
LOCAL = ("xPulsoPartida", "xPartidaAnterior", "xPulsoRearme", "xRearmeAnterior",
         "xPulsoPresenca", "xPresencaAnterior")

# Cada rede é uma série de contatos ligada a uma bobina. "!" indica contato NF.
RUNGS = (
    (("xPartida", "!xPartidaAnterior", "!xInicializando"), "xPulsoPartida", "none"),
    (("xPartida",), "xPartidaAnterior", "none"),
    (("xRearme", "!xRearmeAnterior", "!xInicializando"), "xPulsoRearme", "none"),
    (("xRearme",), "xRearmeAnterior", "none"),
    (("xPresenca", "!xPresencaAnterior"), "xPulsoPresenca", "none"),
    (("xPresenca",), "xPresencaAnterior", "none"),
    (("xPulsoRearme", "!xPartida", "!xFalhaAtiva"), "xAlarme", "reset"),
    (("xFalhaAtiva",), "xAlarme", "set"),
    (("xPulsoPartida", "!xParada", "!xRearme", "!xAlarme"), "xOperando", "set"),
    (("xParada",), "xOperando", "reset"),
    (("xAlarme",), "xOperando", "reset"),
    (("xAbaixoLigar", "xOperando"), "xAquecimento", "set"),
    (("xAcimaDesligar",), "xAquecimento", "reset"),
    (("!xOperando",), "xAquecimento", "reset"),
    (("xFaixaEsteira", "xOperando", "!xAlarme"), "xEsteira", "none"),
    (("xPulsoPresenca", "xEsteira"), "xContarPlaca", "none"),
    (("xZerar", "!xOperando"), "xLimparContagem", "none"),
)


def add(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k: str(v) for k, v in attrs.items()})


def place(parent, x, y):
    add(parent, "position", x=x, y=y)


def out_pin(parent, x=0, y=0, rail=False):
    pin = add(parent, "connectionPointOut", **({"formalParameter": "0"} if rail else {}))
    add(pin, "relPosition", x=x, y=y)


def in_pin(parent, ref, x=0, y=0, from_rail=False):
    pin = add(parent, "connectionPointIn")
    add(pin, "relPosition", x=x, y=y)
    add(pin, "connection", refLocalId=ref, **({"formalParameter": "0"} if from_rail else {}))


def generate():
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    proj = ET.Element("project", xmlns="http://www.plcopen.org/xml/tc6_0200")
    add(proj, "fileHeader", companyName="Bancada didatica", productName="CODESYS",
        productVersion="3.5", creationDateTime=now)
    hdr = add(proj, "contentHeader", name="Forno Industrial", modificationDateTime=now)
    ci = add(hdr, "coordinateInfo")
    for lang in ("fbd", "ld", "sfc"):
        add(add(ci, lang), "scaling", x=1, y=1)
    types = add(proj, "types")
    add(types, "dataTypes")
    pou = add(add(types, "pous"), "pou", name="FB_Forno", pouType="functionBlock")
    interface = add(pou, "interface")
    for section, names in (("inputVars", INPUTS), ("outputVars", OUTPUTS), ("localVars", LOCAL)):
        group = add(interface, section)
        for name in names:
            add(add(add(group, "variable", name=name), "type"), "BOOL")
    body = add(add(pou, "body"), "LD")
    for index, (contacts, output, storage) in enumerate(RUNGS):
        y = 60 + 70 * index
        code = 10 * (index + 1)
        left = add(body, "leftPowerRail", localId=code, height=24, width=4)
        place(left, 20, y - 12)
        out_pin(left, 4, 12, rail=True)
        previous = code
        for column, name in enumerate(contacts):
            code += 1
            ct = add(body, "contact", localId=code, height=24, width=22,
                     negated="true" if name.startswith("!") else "false")
            place(ct, 90 + column * 105, y - 12)
            in_pin(ct, previous, 0, 12, from_rail=(column == 0))
            out_pin(ct, 22, 12)
            add(ct, "variable").text = name.lstrip("!")
            previous = code
        coil = add(body, "coil", localId=code+1, height=24, width=24,
                   storage=storage, negated="false")
        place(coil, 550, y - 12)
        in_pin(coil, previous, 0, 12)
        out_pin(coil, 24, 12)
        add(coil, "variable").text = output
        right = add(body, "rightPowerRail", localId=code+2, height=24, width=4)
        place(right, 640, y - 12)
        in_pin(right, code+1, 0, 12)
    add(add(proj, "instances"), "configurations")
    tree = ET.ElementTree(proj)
    ET.indent(tree, space="  ")
    tree.write(Path(__file__).with_name("FB_Forno.xml"), encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    generate()
