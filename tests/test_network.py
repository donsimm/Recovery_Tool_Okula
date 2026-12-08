import ipaddress
import unittest

from okula_recovery import network

IP_ADDR = """\
2: enp2s0    inet 192.168.1.20/24 brd 192.168.1.255 scope global dynamic enp2s0\\       valid_lft 86000sec
3: wlan0    inet 10.0.0.5/16 brd 10.0.255.255 scope global wlan0\\       valid_lft forever
"""


class ParseTest(unittest.TestCase):
    def test_ip_addr(self):
        ifaces = network.parse_ip_addr(IP_ADDR)
        self.assertEqual(ifaces, [ipaddress.IPv4Interface("192.168.1.20/24"),
                                  ipaddress.IPv4Interface("10.0.0.5/16")])

    def test_bridge_br0(self):
        # Nach dem Einrichten der Brücke (I-001) hat br0 die Adresse, eno2 keine IPv4 mehr
        out = "5: br0    inet 192.168.110.199/24 brd 192.168.110.255 scope global dynamic noprefixroute br0\n"
        self.assertEqual([str(i) for i in network.parse_ip_addr(out)], ["192.168.110.199/24"])


if __name__ == "__main__":
    unittest.main()
