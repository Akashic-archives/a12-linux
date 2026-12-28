// SPDX-License-Identifier: GPL-2.0-only
// Copyright (c) 2026 Akashic-archives
// Test only. Show the screen's settings and draw a test picture:
//   a white frame around the edge, then red, green, blue and grey bars from top to bottom,
//   and a white square in the top left corner.
// Usage: fbtest        draw, but do not tell the driver
//        fbtest pan    draw, then ask the driver to show it (FBIOPAN_DISPLAY)
#include <fcntl.h>
#include <linux/fb.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>

static struct fb_var_screeninfo var;
static struct fb_fix_screeninfo fix;

static uint32_t part(struct fb_bitfield field, unsigned value) {
  return field.length ? (value >> (8 - field.length)) << field.offset : 0;
}

static uint32_t color(unsigned red, unsigned green, unsigned blue) {
  return part(var.red, red) | part(var.green, green) | part(var.blue, blue) |
         part(var.transp, 255);
}

int main(int argc, char **argv) {
  int fb = open("/dev/fb0", O_RDWR);
  if (fb < 0 || ioctl(fb, FBIOGET_VSCREENINFO, &var) || ioctl(fb, FBIOGET_FSCREENINFO, &fix)) {
    perror("/dev/fb0");
    return 1;
  }
  printf("visible %ux%u, memory %ux%u, offset %u,%u, %u bits, line %u bytes, memory %u bytes\n",
         var.xres, var.yres, var.xres_virtual, var.yres_virtual, var.xoffset, var.yoffset,
         var.bits_per_pixel, fix.line_length, fix.smem_len);
  printf("offset/length: red %u/%u green %u/%u blue %u/%u alpha %u/%u, pan step %u\n",
         var.red.offset, var.red.length, var.green.offset, var.green.length,
         var.blue.offset, var.blue.length, var.transp.offset, var.transp.length, fix.ypanstep);
  if (var.bits_per_pixel != 32) return 1;

  uint8_t *memory = mmap(0, fix.smem_len, PROT_READ | PROT_WRITE, MAP_SHARED, fb, 0);
  if (memory == MAP_FAILED) {
    perror("mmap");
    return 1;
  }
  uint32_t white = color(255, 255, 255);
  uint32_t bars[4] = {color(255, 0, 0), color(0, 255, 0), color(0, 0, 255), color(90, 90, 90)};
  for (unsigned y = 0; y < var.yres; y++) {
    uint32_t *line = (uint32_t *)(memory + (var.yoffset + y) * fix.line_length);
    for (unsigned x = 0; x < var.xres; x++) {
      int frame = x < 8 || y < 8 || x >= var.xres - 8 || y >= var.yres - 8;
      int square = x < 150 && y < 150;
      line[x] = frame || square ? white : bars[y * 4 / var.yres];
    }
  }
  puts("drawn");
  if (argc > 1 && !strcmp(argv[1], "pan")) {
    var.activate = FB_ACTIVATE_NOW;
    if (ioctl(fb, FBIOPAN_DISPLAY, &var)) {
      perror("FBIOPAN_DISPLAY");
      return 1;
    }
    puts("pan accepted");
  }
  return 0;
}
