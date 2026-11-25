"""Cliente da interface DWR do ScadaBR local; nao grava credenciais em arquivo."""
import json
import os
import re
import time
import uuid
from urllib.parse import quote

import requests


class ScadaApi:
    def __init__(self):
        self.base = os.environ.get('SCADABR_URL', 'http://localhost:8081/ScadaBR/').rstrip('/') + '/'
        self.session = requests.Session()
        self.session.trust_env = False
        self.script_session = 'pid_' + uuid.uuid4().hex
        response = self.session.post(self.base + 'login.htm', data={
            'username': os.environ.get('SCADABR_USER', 'admin'),
            'password': os.environ.get('SCADABR_PASSWORD', 'admin')}, timeout=15)
        response.raise_for_status()
        if 'name="password"' in response.text:
            raise RuntimeError('Login do ScadaBR recusado; configure SCADABR_USER e SCADABR_PASSWORD.')

    def call(self, script, method, args=(), page='emport.shtm'):
        lines = ['callCount=1', 'page=/ScadaBR/' + page, 'httpSessionId=',
                 'scriptSessionId=' + self.script_session,
                 'c0-scriptName=' + script, 'c0-methodName=' + method, 'c0-id=0']
        for index, value in enumerate(args):
            if isinstance(value, bool):
                encoded = 'boolean:' + str(value).lower()
            elif isinstance(value, (int, float)):
                encoded = 'number:' + str(value)
            else:
                encoded = 'string:' + quote(str(value), safe='')
            lines.append(f'c0-param{index}={encoded}')
        lines.append('batchId=0')
        response = self.session.post(self.base + f'dwr/call/plaincall/{script}.{method}.dwr',
                                     data='\n'.join(lines) + '\n', timeout=30,
                                     headers={'Content-Type': 'text/plain', 'Referer': self.base + page})
        response.raise_for_status()
        if '_remoteHandleException' in response.text or '_handleError' in response.text:
            raise RuntimeError(response.text)
        return response.text

    def export(self):
        args = [2, True, False, True, True, False, False, False, False, False,
                False, False, True, False, False, False, 100, False, False]
        raw = self.call('EmportDwr', 'createExportData', args)
        match = re.search(r'_remoteHandleCallback\([^,]+,[^,]+,(".*")\);', raw, re.S)
        if not match:
            raise RuntimeError(raw)
        return json.loads(json.loads(match.group(1)))

    def import_config(self, config):
        initial = self.call('EmportDwr', 'importData', [json.dumps(config, ensure_ascii=False)])
        if 'importStarted=true' not in initial:
            raise RuntimeError(initial)
        for _ in range(80):
            time.sleep(0.5)
            raw = self.call('EmportDwr', 'importUpdate')
            if 'complete=true' in raw:
                return raw
        raise RuntimeError('A importacao nao concluiu dentro de 40 segundos.')
