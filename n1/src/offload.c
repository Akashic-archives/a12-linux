// SPDX-License-Identifier: GPL-2.0-only
// Copyright (c) 2026 Akashic-archives
// Show which jobs a network card says it does itself ("offload"), or turn them off.
// Usage: offload CARD        show
//        offload CARD off    turn all of them off, then show
#include <linux/ethtool.h>
#include <linux/sockios.h>
#include <net/if.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>

static const struct { const char *name; unsigned get, set; } jobs[] = {
  // Large packets first: they depend on the two others.
  {"split large packets, TCP (tso)", ETHTOOL_GTSO, ETHTOOL_STSO},
  {"split large packets, general (gso)", ETHTOOL_GGSO, ETHTOOL_SGSO},
  {"send a packet in pieces (sg)", ETHTOOL_GSG, ETHTOOL_SSG},
  {"calculate checksums, sending", ETHTOOL_GTXCSUM, ETHTOOL_STXCSUM},
  {"check checksums, receiving", ETHTOOL_GRXCSUM, ETHTOOL_SRXCSUM},
};

int main(int argc, char **argv) {
  if (argc < 2 || (argc > 2 && strcmp(argv[2], "off"))) {
    fprintf(stderr, "usage: offload CARD [off]\n");
    return 2;
  }
  int sock = socket(AF_INET, SOCK_DGRAM, 0);
  int result = 0;
  for (unsigned i = 0; i < sizeof jobs / sizeof *jobs; i++) {
    struct ethtool_value value = {0};
    struct ifreq request = {0};
    strncpy(request.ifr_name, argv[1], IFNAMSIZ - 1);
    request.ifr_data = (void *)&value;
    if (argc > 2) {
      value.cmd = jobs[i].set;
      if (ioctl(sock, SIOCETHTOOL, &request)) { perror(jobs[i].name); result = 1; }
    }
    value.cmd = jobs[i].get;
    if (ioctl(sock, SIOCETHTOOL, &request)) { perror(jobs[i].name); result = 1; continue; }
    printf("%-36s %s\n", jobs[i].name, value.data ? "on" : "off");
  }
  return result;
}
