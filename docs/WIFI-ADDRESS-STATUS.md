# Local Wi-Fi IP in the stock top status bar

Duo Lite's actual Wi-Fi service starts wpa_supplicant and udhcpc on
wlan0. The existing notification tick reads its operstate. Once per
second at most, when up, its local kernel interface list yields an
IPv4 address on that same UP/RUNNING interface. No DNS, WAN/public-IP
service, command execution, traffic, SSID, credentials or logging is
added. Missing DHCP, a failed enumeration or down/missing wlan0 clears
the cached address. A changed address redraws without a sound. While
idle, event checks now wake in at most a second while connected or two
seconds while disconnected. A failed kernel query does not keep a
stale string.

The Rnds (stock dark/light) top status bar measures text between version
and date/time, including battery mode and actual panel width. The
address uses that free area, reduces font size if needed and hides
rather than truncates/overlaps if space is insufficient. A parental
time-limit pill takes precedence. RGDS narrow screens keep their
unmodified status if the complete address cannot fit. Settings pages
and custom themes lacking that version/date bar are intentionally
unchanged, as are bottom/game panels.

The fixture exercises exact interface selection and flags, invalid
addresses, missing DHCP, renewal and disconnect with no actual interface
enumeration. Headless script injection exists only in the headless
runner and verifies an address using documentation-only IPv4 on both
1280 and 1707 top width, its removal, settings/bottom pixel invariance.
No real Wi-Fi, network or device is required.
