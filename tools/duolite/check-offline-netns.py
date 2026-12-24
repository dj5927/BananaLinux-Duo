#!/usr/bin/env python3
"""Check the current process' network namespace; never inspect stale sysfs."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

def require(condition, message):
    if not condition:
        raise ValueError(message)

IPV4_HEADER = "Iface Destination Gateway Flags RefCnt Use Metric Mask MTU Window IRTT".split()

def all_tables(routes, family):
    require(isinstance(routes,list), f"invalid netlink IPv{family} route table")
    for route in routes:
        require(isinstance(route,dict) and
                (route.get("dev")=="lo" or
                 ("dev" not in route and route.get("type") in ("unreachable","prohibit","blackhole","throw"))) and
                isinstance(route.get("dst"),str) and
                not any(key in route for key in ("gateway","via","multipath","nexthops","nhid","encap")),
                f"unexpected netlink IPv{family} non-loopback or indirect route")
    return len(routes)

def netlink_routes(family):
    # Actual read-only RTM_GETROUTE dump of every table in the current netns.
    # No route addresses are logged; malformed/failed command must reject.
    try:
        run=subprocess.run(["/usr/sbin/ip","-j",f"-{family}","route","show","table","all"],
                           stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                           text=True,timeout=10,check=True)
        return json.loads(run.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        raise ValueError(f"netlink IPv{family} all-table route probe unavailable") from None

def prove(host, current, dev, route4, route6, status, uid, routes4, routes6):
    require(re.fullmatch(r"net:\[\d+\]",host) and re.fullmatch(r"net:\[\d+\]",current),
            "missing or malformed namespace identity")
    require(host != current, "build remains in runner network namespace")
    require(uid != 0, "offline build must be non-root")
    interfaces=[]
    lines=dev.splitlines()
    require(len(lines)>=3 and "Inter-|" in lines[0] and "face" in lines[1], "invalid proc network device table")
    for line in lines[2:]:
        if not line.strip(): continue
        require(":" in line, "invalid interface record")
        interfaces.append(line.split(":",1)[0].strip())
    require(interfaces==["lo"], f"expected only loopback, observed {interfaces!r}")
    # Linux v6.8 fib_route_seq_start returns NULL before header emission
    # if RT_TABLE_MAIN has not been allocated. A freshly isolated netns can
    # therefore expose a successful zero-byte proc read (not malformed).
    # https://raw.githubusercontent.com/torvalds/linux/v6.8/net/ipv4/fib_trie.c
    rows=route4.splitlines()
    if route4 == "":
        header="absent (zero-byte read: main FIB may not exist)"
        ipv4_rows=0
    else:
        require(rows and rows[0].split()==IPV4_HEADER,
                f"invalid proc IPv4 route table (header fields={len(rows[0].split()) if rows else 0}, subsequent rows={max(0,len(rows)-1)})")
        header=" ".join(rows[0].split())
        ipv4_rows=0
        for row in rows[1:]:
            require(bool(row.strip()), "unexpected blank IPv4 route row")
            fields=row.split()
            require(len(fields)==11 and fields[0]=="lo" and fields[2]=="00000000"
                    and all(re.fullmatch(r"[0-9A-Fa-f]{8}",fields[i]) for i in (1,2,7))
                    and re.fullmatch(r"[0-9A-Fa-f]{4}",fields[3])
                    and all(fields[i].isdigit() for i in (4,5,6,8,9,10)),
                    "unexpected or malformed IPv4 route or gateway")
            ipv4_rows+=1
    # Unlike /proc/net/route (main table only), actual netlink checks all
    # tables, including a missing main table. Never accept empty proc as
    # sufficient evidence in isolation.
    net4=all_tables(routes4,4)
    net6=all_tables(routes6,6)
    # IPv6 may be disabled. Linux sometimes exposes an unreachable default
    # route on lo while it is down. No route may name a non-loopback interface.
    ipv6_rows=0
    if route6 is not None:
        for row in route6.splitlines():
            if row.strip():
                fields=row.split()
                require(len(fields)==10 and fields[-1]=="lo" and fields[4]=="0"*32
                        and all(re.fullmatch(r"[0-9A-Fa-f]{32}",fields[i]) for i in (0,2,4))
                        and all(re.fullmatch(r"[0-9A-Fa-f]{2}",fields[i]) for i in (1,3))
                        and all(re.fullmatch(r"[0-9A-Fa-f]{8}",fields[i]) for i in (5,6,7,8)),
                        "unexpected or malformed IPv6 route or gateway")
                ipv6_rows+=1
    values={}
    for line in status.splitlines():
        if ":" in line:
            key,value=line.split(":",1); values[key]=value.strip()
    for key in ("CapInh","CapPrm","CapEff","CapAmb"):
        value=values.get(key,"")
        require(re.fullmatch(r"[0-9a-fA-F]+",value) and int(value,16)==0,
                f"nonzero or unknown {key}")
    require(values.get("NoNewPrivs")=="1", "no-new-privileges is not set")
    return (f"Offline namespace proven: runner={host}, build={current}, uid={uid}, lo only, no external route, no privilege gain\n"
            f"Proc IPv4 header: {header}; rows={ipv4_rows}; IPv6 rows={ipv6_rows}; netlink all tables v4={net4}, v6={net6}")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("host", help="runner namespace identity captured before sudo unshare")
    args=parser.parse_args()
    proc=Path("/proc/self")
    try:
        current=os.readlink(proc/"ns/net")
        require(current != args.host, "build remains in runner network namespace")
        route6=proc/"net/ipv6_route"
        print(prove(args.host, current,
                    (proc/"net/dev").read_text(), (proc/"net/route").read_text(),
                    route6.read_text() if route6.exists() else None,
                    (proc/"status").read_text(), os.geteuid(), netlink_routes(4), netlink_routes(6)))
    except (OSError, ValueError) as error:
        print(f"Offline namespace rejected: {error}", file=sys.stderr)
        return 2
    return 0

if __name__=="__main__":
    sys.exit(main())
