import unittest
from front_audio import client_route

CARD = ' 0 [RetroidPocketDu]: sm4250 - RetroidPocketDuoLite'
PCM = ('pcm.!default { type asym playback.pcm { type plug slave { pcm %s '
       'format S16_LE channels 2 rate 48000 } } capture.pcm { type plug '
       'route_policy copy slave { pcm "hw:0,2" format S16_LE channels 1 rate 48000 } } }\n'
       'ctl.!default { type hw card 0 }\n')


class Routes(unittest.TestCase):
    def test_local(self):
        for device in ['"hw:0,0"', '"hw:0,1"', '{ type banana_eq slave.pcm "hw:0,0" }']:
            route = PCM % device
            result = client_route(route, CARD)
            self.assertIn('type pipewire', result)
            self.assertEqual(result.split(' capture.pcm ')[1], route.split(' capture.pcm ')[1])
            self.assertIsNone(client_route(result, CARD))

    def test_other(self):
        for device in ['"hw:1,0"', '"hw:0,2"', '"null"', '"bluealsa"', '"dmix"',
                       '{ type banana_eq slave.pcm "hw:0,1" }']:
            self.assertIsNone(client_route(PCM % device, CARD))
        for card in [' 0 [USB]', '', '1 [RetroidPocketDu]']:
            self.assertIsNone(client_route(PCM % '"hw:0,0"', card))


if __name__ == '__main__':
    unittest.main()
