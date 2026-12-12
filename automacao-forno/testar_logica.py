"""Simula os ciclos das instruções usadas em Forno_Simulacao.il."""
from collections import defaultdict
from operator import eq, ge, gt, le, lt
from pathlib import Path
import unittest

SOURCE = Path(__file__).with_name("Forno_Simulacao.il")
COMPARE = {"=": eq, ">=": ge, ">": gt, "<=": le, "<": lt}


class Plc:
    def __init__(self):
        self.data = defaultdict(int)
        self.first = True
        self.instructions = []
        for line in SOURCE.read_text(encoding="utf-8").splitlines():
            line = line.split(";", 1)[0].strip()
            if line:
                self.instructions.append(line.split(","))

    def read(self, operand):
        if operand.startswith("K"):
            return int(operand[1:])
        return self.data[operand]

    def scan(self, **inputs):
        self.data.update(inputs)
        self.data["M1002"] = int(self.first)
        rung = None
        for instruction, *args in self.instructions:
            if instruction in {"LD", "LDI", "AND", "ANI", "OR", "ORI"}:
                bit = bool(self.read(args[0]))
                if instruction.endswith("I"):
                    bit = not bit
                if instruction.startswith("LD"):
                    rung = bit
                elif instruction.startswith("AN"):
                    rung = rung and bit
                else:
                    rung = rung or bit
            elif any(instruction.startswith(prefix) for prefix in ("LD", "AND", "OR")):
                prefix = next(p for p in ("LD", "AND", "OR") if instruction.startswith(p))
                result = COMPARE[instruction[len(prefix):]](*(self.read(a) for a in args))
                if prefix == "LD":
                    rung = result
                elif prefix == "AND":
                    rung = rung and result
                else:
                    rung = rung or result
            elif instruction == "OUT":
                self.data[args[0]] = int(bool(rung))
            elif instruction in {"SET", "RST", "MOV", "INC"}:
                if rung:
                    if instruction == "MOV":
                        self.data[args[1]] = self.read(args[0])
                    elif instruction == "INC":
                        self.data[args[0]] += 1
                    else:
                        self.data[args[0]] = int(instruction == "SET")
            else:
                raise ValueError(f"Instrução não suportada: {instruction}")
        self.first = False
        return tuple(self.data[k] for k in ("M20", "M21", "M22", "D110"))


class TestForno(unittest.TestCase):
    def setUp(self):
        self.plc = Plc()
        self.scan = self.plc.scan
        self.assertEqual(self.scan(D100=25), (0, 0, 0, 0))

    def start_at(self, temperature):
        self.scan(D100=temperature, M0=1)
        return self.scan(M0=0)

    def test_partida_pre_aquecimento_histerese_e_faixa_esteira(self):
        self.assertEqual(self.start_at(25), (1, 0, 0, 0))
        self.assertEqual(self.scan(D100=29), (1, 1, 0, 0))
        self.assertEqual(self.scan(D100=30), (1, 1, 0, 0))
        self.assertEqual(self.scan(D100=31), (0, 1, 0, 0))
        self.assertEqual(self.scan(D100=32), (0, 1, 0, 0))
        self.assertEqual(self.scan(D100=33), (0, 0, 0, 0))
        self.assertEqual(self.scan(D100=30), (0, 1, 0, 0))
        self.assertEqual(self.scan(D100=28), (1, 0, 0, 0))

    def test_presenca_uma_contagem_por_borda_e_sem_fila(self):
        self.scan(D100=25, M3=1)
        self.start_at(29)
        self.assertEqual(self.scan(M3=1), (1, 1, 0, 0))
        self.scan(M3=0)
        self.assertEqual(self.scan(M3=1), (1, 1, 0, 1))
        self.assertEqual(self.scan(M3=1), (1, 1, 0, 1))
        self.scan(M3=0)
        self.assertEqual(self.scan(M3=1), (1, 1, 0, 2))
        self.assertEqual(self.scan(M6=1), (1, 1, 0, 2))
        self.assertEqual(self.scan(M1=1), (0, 0, 0, 0))

    def test_vibracao_bloqueia_os_dois_atuadores_e_exige_nova_partida(self):
        self.assertEqual(self.start_at(29), (1, 1, 0, 0))
        self.assertEqual(self.scan(M4=1, M3=1, M2=1), (0, 0, 1, 0))
        self.assertEqual(self.scan(M4=0, M0=1), (0, 0, 1, 0))
        self.assertEqual(self.scan(M0=0), (0, 0, 1, 0))
        self.assertEqual(self.scan(M2=0), (0, 0, 1, 0))
        self.assertEqual(self.scan(M2=1), (0, 0, 0, 0))
        self.assertEqual(self.scan(M2=0), (0, 0, 0, 0))
        self.assertEqual(self.start_at(29), (1, 1, 0, 0))

    def test_sobretemperatura_e_falha_do_sensor(self):
        for inputs in ({"D100":45}, {"M5":1}, {"D100":-1}):
            with self.subTest(inputs=inputs):
                self.setUp()
                self.start_at(29)
                self.assertEqual(self.scan(**inputs), (0, 0, 1, 0))
                self.assertEqual(self.scan(D100=29, M5=0), (0, 0, 1, 0))

    def test_parada_tem_prioridade_e_partida_mantida_nao_religa(self):
        self.assertEqual(self.scan(D100=29, M0=1, M1=1), (0, 0, 0, 0))
        self.assertEqual(self.scan(M1=0), (0, 0, 0, 0))
        self.scan(M0=0)
        self.assertEqual(self.scan(M0=1), (1, 1, 0, 0))
        self.assertEqual(self.scan(M1=1), (0, 0, 0, 0))

    def test_primeiro_ciclo_e_saturacao_do_contador(self):
        plc = Plc()
        plc.data.update(M20=1, M12=1, D110=7)
        self.assertEqual(plc.scan(D100=29, M0=1), (0, 0, 0, 0))
        self.assertEqual(plc.scan(), (0, 0, 0, 0))
        plc.scan(M0=0)
        plc.scan(M0=1)
        plc.data["D110"] = 32767
        self.assertEqual(plc.scan(M3=1), (1, 1, 0, 32767))


if __name__ == "__main__":
    unittest.main(verbosity=2)
