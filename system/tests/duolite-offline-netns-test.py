#!/usr/bin/env python3
"""Test positive and negative namespace evidence without privileged operations."""
import importlib.util
from pathlib import Path
import unittest
path=Path(__file__).resolve().parents[2]/"tools/duolite/check-offline-netns.py"
spec=importlib.util.spec_from_file_location("offline",path)
module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
DEV="Inter-| Receive | Transmit\n face | bytes packets | bytes packets\n lo: 0 0 0 0\n"
ROUTE="Iface Destination Gateway Flags RefCnt Use Metric Mask MTU Window IRTT\n"
IP6="00000000000000000000000000000000 00 00000000000000000000000000000000 00 00000000000000000000000000000000 ffffffff 00000000 00000000 00200200 lo\n"
STATUS="CapInh: 0000000000000000\nCapPrm: 0000000000000000\nCapEff: 0000000000000000\nCapAmb: 0000000000000000\nNoNewPrivs: 1\n"

class TestOffline(unittest.TestCase):
    def check(self,**updates):
        args=dict(host="net:[100]",current="net:[101]",dev=DEV,route4=ROUTE,route6=IP6,status=STATUS,uid=1000,routes4=[],routes6=[])
        args.update(updates)
        return module.prove(**args)
    def test_fresh_loopback(self):
        self.assertIn("Offline namespace proven",self.check())
        self.check(route6=None)
    def test_kernel_zero_byte_main_fib(self):
        self.assertIn("zero-byte read", self.check(route4=""))
        with self.assertRaisesRegex(ValueError,"netlink IPv4"):
            self.check(route4="",routes4=[{"dst":"default","dev":"eth0","gateway":"192.0.2.1"}])
        with self.assertRaisesRegex(ValueError,"netlink IPv4"):
            self.check(route4="",routes4=None)
    def test_kernel_real_header_and_loopback_rows(self):
        # Exact Linux seq_printf header: odd whitespace/tab around Gateway
        # and doubled tab after Mask, padded to width 127.
        kernel_header="Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT".ljust(127)+"\n"
        self.assertIn("rows=0",self.check(route4=kernel_header))
        self.assertIn("rows=1",self.check(route4=kernel_header+"lo\t0000007F\t00000000\t0001\t0\t0\t0\t000000FF\t0\t0\t0   \n",routes4=[{"dst":"127.0.0.0/8","dev":"lo","table":"local"}]))
    def test_netlink_routes(self):
        for update in ({"routes4":[{"dst":"default","dev":"lo","gateway":"192.0.2.1"}]},
                       {"routes6":[{"dst":"::/0","dev":"lo","nexthops":[]}]},
                       {"routes6":[{"dst":"::/0","dev":"eth0"}]},
                       {"routes4":{}},{"routes6":[{}]}):
            with self.assertRaisesRegex(ValueError,"netlink IPv"): self.check(**update)
        self.check(routes6=[{"dst":"::1","dev":"lo","type":"local","table":"local"},{"dst":"default","type":"unreachable"}])
    def test_ipv6_format(self):
        self.assertIn("IPv6 rows=1",self.check(route6=IP6))
        with self.assertRaisesRegex(ValueError,"IPv6"):
            self.check(route6=IP6.replace("ffffffff","not-hex"))

    def test_same_namespace(self):
        with self.assertRaisesRegex(ValueError,"runner network"): self.check(current="net:[100]")
    def test_additional_interface(self):
        with self.assertRaisesRegex(ValueError,"only loopback"): self.check(dev=DEV+" eth0: 0 0 0 0\n")
    def test_external_route(self):
        with self.assertRaisesRegex(ValueError,"IPv4"): self.check(route4=ROUTE+"eth0 00000000 01020304 0003 0 0 0 00000000 0 0 0\n")
        with self.assertRaisesRegex(ValueError,"IPv6"): self.check(route6=IP6.replace(" lo"," eth0"))
    def test_privilege(self):
        with self.assertRaisesRegex(ValueError,"non-root"): self.check(uid=0)
        for cap in ("CapInh","CapPrm","CapEff","CapAmb"):
            with self.assertRaisesRegex(ValueError,cap):
                self.check(status=STATUS.replace(cap+": 0000000000000000",cap+": 0000000000000001"))
        with self.assertRaisesRegex(ValueError,"no-new-privileges"): self.check(status=STATUS.replace("NoNewPrivs: 1","NoNewPrivs: 0"))
    def test_malformed(self):
        with self.assertRaisesRegex(ValueError,"identity"): self.check(host="")
        with self.assertRaisesRegex(ValueError,"device table"): self.check(dev="")
        with self.assertRaisesRegex(ValueError,"route table"): self.check(route4=" \t\n")
if __name__=="__main__": unittest.main()
