// SPDX-License-Identifier: GPL-2.0-only
// Copyright (c) 2026 Akashic-archives
// Test only. Moves a network card into the separate network of another process, so
// that both ends of the USB cable can be tested inside one virtual machine.
#include <linux/netlink.h>
#include <linux/rtnetlink.h>
#include <net/if.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/socket.h>

int main(int argc, char **argv) {
    struct {
        struct nlmsghdr header;
        struct ifinfomsg info;
        struct rtattr attribute;
        int pid;
    } message = {0};
    char reply[4096];

    if (argc != 3 || !if_nametoindex(argv[1])) {
        printf("usage: moveif CARD PID (the card must exist)\n");
        return 1;
    }
    message.header.nlmsg_len = sizeof message;
    message.header.nlmsg_type = RTM_NEWLINK;
    message.header.nlmsg_flags = NLM_F_REQUEST | NLM_F_ACK;
    message.info.ifi_index = if_nametoindex(argv[1]);
    message.attribute.rta_len = RTA_LENGTH(sizeof message.pid);
    message.attribute.rta_type = IFLA_NET_NS_PID;
    message.pid = atoi(argv[2]);

    int link = socket(AF_NETLINK, SOCK_RAW, NETLINK_ROUTE);
    if (send(link, &message, sizeof message, 0) < 0 || recv(link, reply, sizeof reply, 0) < 0) {
        perror("moveif");
        return 1;
    }
    struct nlmsgerr *result = NLMSG_DATA((struct nlmsghdr *)reply);
    printf("moved %s to the computer side, error %d\n", argv[1], result->error);
    return result->error != 0;
}
