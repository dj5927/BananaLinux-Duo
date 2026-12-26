import errno
import http.client
import io
from pathlib import Path
import runpy
import ssl
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

client = runpy.run_path(str(Path(sys.argv.pop(1))/'duolite-leaf-online'))
Interrupted = client['InterruptedTransfer']
payload = bytes(range(256))*2050
total = len(payload)
chunk = 256*1024


class Reply(io.BytesIO):
    def __init__(self,body,start):
        super().__init__(body)
        self.status = 206 if start else 200
        self.headers = {'Content-Range':f'bytes {start}-{total-1}/{total}'}


class Offline(client['DirectHTTP']):
    def __init__(self, actions):
        self.steps = iter(actions)
        self.offsets = []

    def request(self,url,offset):
        self.offsets.append(offset)
        step=next(self.steps)
        if isinstance(step,Exception):
            raise step
        if step=='restart':
            return Reply(payload,0)
        if step=='bad':
            return Reply(payload[offset:],offset+1)
        if step=='cut':
            return Reply(payload[offset:offset+chunk],offset)
        if step=='broken':
            reply = Reply(b'',offset)
            def fail(n):
                raise http.client.IncompleteRead(b'partial')
            reply.read = fail
            return reply
        return Reply(payload[offset:],offset)


class Test(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'part'
        wait=patch('time.sleep')
        wait.start()
        self.addCleanup(wait.stop)

    def transfer(self, steps, progress=lambda _:None):
        self.http=Offline(steps)
        self.http.transfer('offline',self.path,total,progress)

    def test_two_cuts(self):
        self.transfer(['cut','cut','ok'])
        self.assertEqual(self.http.offsets,[0,chunk,2*chunk])
        self.assertEqual(self.path.read_bytes(),payload)

    def test_restart(self):
        self.transfer(['cut','restart'])
        self.assertEqual(self.path.read_bytes(),payload)

    def test_transient(self):
        for error in ('broken',TimeoutError(),URLError(ConnectionResetError()),
                      HTTPError('offline',503,'down',{},None)):
            self.path.unlink(missing_ok=True)
            self.transfer([error,'ok'])
            self.assertEqual(self.http.offsets,[0,0])
            self.assertEqual(self.path.read_bytes(),payload)

    def test_range(self):
        with self.assertRaisesRegex(ValueError,'bad resumed range'):
            self.transfer(['cut','bad'])
        self.assertEqual(self.path.read_bytes(),payload[:chunk])

    def test_exhaustion(self):
        with self.assertRaises(Interrupted):
            self.transfer(['cut','broken',TimeoutError()])
        self.assertEqual(self.http.offsets,[0,chunk,chunk])
        self.assertEqual(self.path.read_bytes(),payload[:chunk])

    def test_no_retry(self):
        for error in (HTTPError('offline',403,'no',{},None),URLError(ssl.SSLError())):
            with self.assertRaises(type(error)):
                self.transfer([error])
            self.assertEqual(self.http.offsets,[0])

    def test_cancel_and_card(self):
        for exc in (client['Cancelled'](),ValueError('external card changed'),OSError(errno.EIO,'SD')):
            def cancel(_):
                if self.path.stat().st_size==chunk:
                    raise exc
            self.path.unlink(missing_ok=True)
            with self.assertRaises(type(exc)):
                self.transfer(['cut','ok'],cancel)
            self.assertEqual(self.http.offsets,[0])

    def test_cancel_wait(self):
        with self.assertRaises(client['Cancelled']):
            self.transfer([TimeoutError()],lambda _:(_ for _ in ()).throw(client['Cancelled']()))
        self.assertEqual(self.http.offsets,[0])

    def test_local_errors(self):
        for exc in (TimeoutError(),OSError(errno.ENOSPC,'space')):
            with self.assertRaises(type(exc)):
                self.transfer(['ok'],lambda _:(_ for _ in ()).throw(exc))
            self.assertEqual(self.http.offsets,[0])

    def test_messages(self):
        for cause,token in [(OSError(errno.ENOSPC,'private'),'공간'),(ssl.SSLError('private'),'시간'),
                            (ValueError('wrong signature private'),'서명'),
                            (ValueError('external card changed private'),'SD'),
                            (Interrupted('private'),'Wi-Fi')]:
            text=client['describe_failure'](cause,True)
            self.assertIn(token,text)
            self.assertNotIn('private',text)
            self.assertTrue(client['describe_failure'](cause,False).isascii())


unittest.main(verbosity=2)
