"""Prepara uma pasta Arduino IDE contendo somente o firmware v2 selecionado."""
import hashlib
import shutil
from pathlib import Path
from firmware_contract import FIRMWARE, firmware_contract


def main():
    contract = firmware_contract()
    directory = Path(__file__).resolve().parent / 'dados' / 'firmware' / 'pid_ferro_solda_v2'
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / FIRMWARE.name
    shutil.copyfile(FIRMWARE, destination)
    if hashlib.sha256(destination.read_bytes()).hexdigest() != contract['sha256']:
        raise RuntimeError('A copia preparada difere do firmware selecionado.')
    print('Abra este sketch na Arduino IDE:', destination)
    print('Arquivo original preservado. Nenhuma gravacao realizada na placa.')


if __name__ == '__main__':
    main()
