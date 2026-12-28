// SPDX-License-Identifier: GPL-2.0-only
// Copyright (c) 2026 Akashic-archives
// A small terminal: runs a shell and draws its text on the phone's screen.
//   fbshell         run a shell on the screen
//   fbshell type    send the keys of this terminal (for example over SSH) to that shell;
//                   Ctrl-] ends it
// It understands the common control codes of the Linux console (TERM=linux).
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/fb.h>
#include <poll.h>
#include <pty.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <termios.h>
#include <unistd.h>
#include "font.h"

#define KEYS "/run/keys"        // what "fbshell type" writes and the terminal reads
enum {
  MARGIN_TOP = 88,              // room for the camera notch and the round corners
  MARGIN_BOTTOM = 40,
  MARGIN_SIDE = 8,
  MAX_COLS = 200,
  MAX_ROWS = 200,
};
enum { UNDERLINE = 1, REVERSE = 2, BOLD = 4 };

typedef struct { uint16_t code; uint8_t fg, bg, style; } Cell;

// --- State ---------------------------------------------------------------------------

static struct fb_var_screeninfo var;
static struct fb_fix_screeninfo fix;
static uint8_t *memory;
static int fb, shell;           // screen, and our end of the shell's terminal

static int cols, rows;
static Cell grid[MAX_ROWS][MAX_COLS], other[MAX_ROWS][MAX_COLS];   // other: second screen
static uint8_t changed[MAX_ROWS];
static int x, y, saved_x, saved_y, wrap;   // wrap: the line is full, continue on the next
static int top, bottom;                    // the part that scrolls
static int show_cursor = 1, second_screen, line_drawing;
enum { DEFAULT_FG = 7, DEFAULT_BG = 0 };
static Cell pen = {' ', DEFAULT_FG, DEFAULT_BG, 0}, saved_pen;

// --- Drawing -------------------------------------------------------------------------

static uint32_t color(int index) {
  static const uint32_t basic[16] = {
    0x101014, 0xd05050, 0x60b860, 0xd0a040, 0x5a90e0, 0xb070d0, 0x50b8c0, 0xd0d0d0,
    0x707070, 0xff7070, 0x80e080, 0xffd060, 0x80b0ff, 0xd090ff, 0x70e0e8, 0xffffff,
  };
  int r, g, b;
  if (index < 16) {
    r = basic[index] >> 16, g = basic[index] >> 8 & 255, b = basic[index] & 255;
  } else if (index < 232) {     // a cube of 6 x 6 x 6 colors
    index -= 16;
    r = index / 36, g = index / 6 % 6, b = index % 6;
    r = r ? 55 + 40 * r : 0, g = g ? 55 + 40 * g : 0, b = b ? 55 + 40 * b : 0;
  } else {
    r = g = b = 8 + 10 * (index - 232);
  }
  return r << var.red.offset | g << var.green.offset | b << var.blue.offset |
         255u << var.transp.offset;
}

static const uint16_t *glyph(int code) {
  int low = 0, high = FONT_COUNT - 1;
  while (low <= high) {
    int middle = (low + high) / 2;
    if (font[middle].code == code) return font[middle].rows;
    if (font[middle].code < code) low = middle + 1;
    else high = middle - 1;
  }
  return code == '?' ? font[0].rows : glyph('?');
}

static void draw_cell(int row, int col) {
  Cell c = grid[row][col];
  int reverse = !!(c.style & REVERSE) ^ (show_cursor && row == y && col == x);
  uint32_t fg = color(c.style & BOLD && c.fg < 8 ? c.fg + 8 : c.fg), bg = color(c.bg);
  if (reverse) { uint32_t swap = fg; fg = bg; bg = swap; }
  const uint16_t *bits = glyph(c.code);
  for (int i = 0; i < FONT_H; i++) {
    unsigned line = i == FONT_H - 2 && c.style & UNDERLINE ? 0xffff : bits[i];
    uint32_t *pixel = (uint32_t *)(memory + (MARGIN_TOP + row * FONT_H + i) * fix.line_length)
                      + MARGIN_SIDE + col * FONT_W;
    for (int j = 0; j < FONT_W; j++) pixel[j] = line >> (15 - j) & 1 ? fg : bg;
  }
}

static void draw(void) {
  static int old_y;
  changed[old_y] = changed[y] = 1;      // the cursor may have moved
  old_y = y;
  for (int row = 0; row < rows; row++) {
    if (!changed[row]) continue;
    for (int col = 0; col < cols; col++) draw_cell(row, col);
    changed[row] = 0;
  }
  var.activate = FB_ACTIVATE_NOW;
  ioctl(fb, FBIOPAN_DISPLAY, &var);     // tell the driver to show it
}

static int open_screen(void) {
  fb = open("/dev/fb0", O_RDWR | O_CLOEXEC);
  if (fb < 0 || ioctl(fb, FBIOGET_VSCREENINFO, &var) || ioctl(fb, FBIOGET_FSCREENINFO, &fix))
    return -1;
  if (var.bits_per_pixel != 32) { errno = EINVAL; return -1; }
  memory = mmap(0, fix.smem_len, PROT_READ | PROT_WRITE, MAP_SHARED, fb, 0);
  if (memory == MAP_FAILED) return -1;
  var.yoffset = 0;
  uint32_t *pixel = (uint32_t *)memory;
  for (unsigned i = 0; i < var.yres * fix.line_length / 4; i++) pixel[i] = color(DEFAULT_BG);
  cols = (var.xres - 2 * MARGIN_SIDE) / FONT_W;
  rows = (var.yres - MARGIN_TOP - MARGIN_BOTTOM) / FONT_H;
  if (cols > MAX_COLS) cols = MAX_COLS;
  if (rows > MAX_ROWS) rows = MAX_ROWS;
  return 0;
}

// --- Changing the text ---------------------------------------------------------------

static int limit(int value, int low, int high) {
  return value < low ? low : value > high ? high : value;
}

static void clear(int row, int from, int to) {      // columns from..to-1
  Cell empty = {' ', DEFAULT_FG, pen.bg, 0};
  for (int col = from; col < to; col++) grid[row][col] = empty;
  changed[row] = 1;
}

// Move the lines first..last up by count (down if negative) and clear the new ones.
static void scroll(int first, int last, int count) {
  int height = last - first + 1;
  count = limit(count, -height, height);
  int up = count > 0 ? count : 0, down = count < 0 ? -count : 0, keep = height - up - down;
  memmove(grid[first + down], grid[first + up], keep * sizeof grid[0]);
  for (int i = 0; i < up; i++) clear(last - i, 0, cols);
  for (int i = 0; i < down; i++) clear(first + i, 0, cols);
  memset(changed + first, 1, height);
}

static void move(int new_x, int new_y) {
  x = limit(new_x, 0, cols - 1);
  y = limit(new_y, 0, rows - 1);
  wrap = 0;
}

static void next_line(void) {
  if (y == bottom) scroll(top, bottom, 1);
  else if (y < rows - 1) y++;
  wrap = 0;
}

static void put(int code) {
  static const uint16_t lines[] = {     // "j" to "x" while drawing lines
    0x2518, 0x2510, 0x250c, 0x2514, 0x253c, 0x23ba, 0x23bb, 0x2500, 0x23bc, 0x23bd,
    0x251c, 0x2524, 0x2534, 0x252c, 0x2502,
  };
  if (line_drawing && code >= 'j' && code <= 'x') code = lines[code - 'j'];
  if (wrap) { x = 0; next_line(); }
  grid[y][x] = pen;
  grid[y][x].code = code;
  changed[y] = 1;
  if (x == cols - 1) wrap = 1;
  else x++;
}

static void switch_screen(int second) {
  if (second == second_screen) return;
  second_screen = second;
  for (int row = 0; row < rows; row++)
    for (int col = 0; col < cols; col++) {
      Cell swap = grid[row][col];
      grid[row][col] = other[row][col];
      other[row][col] = swap;
    }
  if (second) for (int row = 0; row < rows; row++) clear(row, 0, cols);
  memset(changed, 1, rows);
}

static void reset(void) {
  pen = saved_pen = (Cell){' ', DEFAULT_FG, DEFAULT_BG, 0};
  top = 0, bottom = rows - 1;
  show_cursor = 1, line_drawing = 0;
  saved_x = saved_y = 0;
  switch_screen(0);
  for (int row = 0; row < rows; row++) clear(row, 0, cols);
  move(0, 0);
}

// --- Control codes -------------------------------------------------------------------

static int number[16], numbers;         // the numbers in a control code
static char prefix;                     // "?" or another sign before the numbers

static int value(int i, int normal) { return i < numbers && number[i] ? number[i] : normal; }

static void set_style(void) {
  if (!numbers) number[numbers++] = 0;
  for (int i = 0; i < numbers; i++) {
    int n = number[i];
    if (n == 0) pen.fg = DEFAULT_FG, pen.bg = DEFAULT_BG, pen.style = 0;
    else if (n == 1) pen.style |= BOLD;
    else if (n == 4) pen.style |= UNDERLINE;
    else if (n == 7) pen.style |= REVERSE;
    else if (n == 22) pen.style &= ~BOLD;
    else if (n == 24) pen.style &= ~UNDERLINE;
    else if (n == 27) pen.style &= ~REVERSE;
    else if (n >= 30 && n <= 37) pen.fg = n - 30;
    else if (n == 39) pen.fg = DEFAULT_FG;
    else if (n >= 40 && n <= 47) pen.bg = n - 40;
    else if (n == 49) pen.bg = DEFAULT_BG;
    else if (n >= 90 && n <= 97) pen.fg = n - 90 + 8;
    else if (n >= 100 && n <= 107) pen.bg = n - 100 + 8;
    else if (n == 38 || n == 48) {
      int chosen;
      if (i + 2 < numbers && number[i + 1] == 5) {              // one of 256 colors
        chosen = number[i + 2] & 255;
        i += 2;
      } else if (i + 4 < numbers && number[i + 1] == 2) {       // red, green, blue
        int r = number[i + 2] & 255, g = number[i + 3] & 255, b = number[i + 4] & 255;
        chosen = 16 + 36 * (r * 5 / 255) + 6 * (g * 5 / 255) + b * 5 / 255;
        i += 4;
      } else {
        break;
      }
      if (n == 38) pen.fg = chosen;
      else pen.bg = chosen;
    }
  }
}

static void set_mode(int on) {
  for (int i = 0; i < numbers; i++) {
    if (prefix != '?') continue;
    if (number[i] == 25) show_cursor = on;
    if (number[i] == 1049 || number[i] == 1047 || number[i] == 47) {
      if (on && !second_screen) saved_x = x, saved_y = y;
      switch_screen(on);
      if (!on) move(saved_x, saved_y);
    }
  }
}

static void reply(const char *text) { if (write(shell, text, strlen(text)) < 0) return; }

static void run_code(char letter) {
  int n = value(0, 1);
  if (prefix && letter != 'h' && letter != 'l') return;
  switch (letter) {
    case 'A': move(x, y - n); break;
    case 'B': case 'e': move(x, y + n); break;
    case 'C': case 'a': move(x + n, y); break;
    case 'D': move(x - n, y); break;
    case 'E': move(0, y + n); break;
    case 'F': move(0, y - n); break;
    case 'G': case '`': move(n - 1, y); break;
    case 'd': move(x, n - 1); break;
    case 'H': case 'f': move(value(1, 1) - 1, n - 1); break;
    case 'J':
      n = value(0, 0);
      if (n == 0) clear(y, x, cols);
      if (n == 1) clear(y, 0, x + 1);
      for (int row = 0; row < rows; row++)
        if (n >= 2 || (n == 0 && row > y) || (n == 1 && row < y)) clear(row, 0, cols);
      wrap = 0;
      break;
    case 'K':
      n = value(0, 0);
      clear(y, n == 0 ? x : 0, n == 1 ? x + 1 : cols);
      wrap = 0;
      break;
    case 'L': if (y >= top && y <= bottom) scroll(y, bottom, -n); break;
    case 'M': if (y >= top && y <= bottom) scroll(y, bottom, n); break;
    case 'S': scroll(top, bottom, n); break;
    case 'T': scroll(top, bottom, -n); break;
    case 'P': case '@': {               // remove or insert characters
      n = limit(n, 1, cols - x);
      int keep = cols - x - n;
      if (letter == 'P') {
        memmove(&grid[y][x], &grid[y][x + n], keep * sizeof(Cell));
        clear(y, cols - n, cols);
      } else {
        memmove(&grid[y][x + n], &grid[y][x], keep * sizeof(Cell));
        clear(y, x, x + n);
      }
      break;
    }
    case 'X': clear(y, x, limit(x + n, 0, cols)); break;
    case 'm': set_style(); break;
    case 'h': set_mode(1); break;
    case 'l': set_mode(0); break;
    case 'r': {
      int first = limit(n, 1, rows) - 1, last = limit(value(1, rows), 1, rows) - 1;
      if (first < last) top = first, bottom = last, move(0, 0);
      break;
    }
    case 's': saved_x = x, saved_y = y; break;
    case 'u': move(saved_x, saved_y); break;
    case 'n':
      if (n == 6) {                     // "where is the cursor?"
        char text[32];
        snprintf(text, sizeof text, "\033[%d;%dR", y + 1, x + 1);
        reply(text);
      }
      break;
    case 'c': reply("\033[?6c"); break; // "what are you?" "A Linux console."
  }
}

static void feed(unsigned char byte) {  // one byte from the shell
  static enum { TEXT, ESCAPE, CODE, TITLE, TITLE_ESCAPE, CHARSET, IGNORE } state;
  static int code, more;                // a character of several bytes (UTF-8)

  if (state != TITLE && state != TITLE_ESCAPE && byte < 32 && byte != 27) {
    if (byte == '\r') x = 0, wrap = 0;
    else if (byte == '\n' || byte == 11 || byte == 12) next_line();
    else if (byte == '\b') move(x - 1, y);
    else if (byte == '\t') move((x / 8 + 1) * 8, y);
    else if (byte == 14) line_drawing = 1;
    else if (byte == 15) line_drawing = 0;
    return;
  }
  switch (state) {
    case TEXT:
      if (byte == 27) state = ESCAPE;
      else if (byte < 127) more = 0, put(byte);
      else if (byte >= 0xf0) code = byte & 7, more = 3;
      else if (byte >= 0xe0) code = byte & 15, more = 2;
      else if (byte >= 0xc0) code = byte & 31, more = 1;
      else if (byte >= 0x80 && more) {
        code = code << 6 | (byte & 63);
        if (!--more) put(code <= 0xffff ? code : '?');
      }
      break;
    case ESCAPE:
      state = TEXT;
      if (byte == '[') state = CODE, numbers = 0, prefix = 0, memset(number, 0, sizeof number);
      else if (byte == ']' || byte == 'P' || byte == '_' || byte == '^') state = TITLE;
      else if (byte == '(') state = CHARSET;
      else if (byte == ')' || byte == '#' || byte == '%' || byte == ' ') state = IGNORE;
      else if (byte == '7') saved_x = x, saved_y = y, saved_pen = pen;
      else if (byte == '8') move(saved_x, saved_y), pen = saved_pen;
      else if (byte == 'D') next_line();
      else if (byte == 'E') x = 0, next_line();
      else if (byte == 'M') { if (y == top) scroll(top, bottom, -1); else move(x, y - 1); }
      else if (byte == 'c') reset();
      break;
    case CODE:
      if (byte == 27) state = ESCAPE;
      else if (byte >= '0' && byte <= '9') {
        if (!numbers) numbers = 1;
        number[numbers - 1] = limit(number[numbers - 1] * 10 + byte - '0', 0, 9999);
      } else if (byte == ';' || byte == ':') {
        if (!numbers) numbers = 1;
        if (numbers < 16) numbers++;
      } else if (byte >= '<' && byte <= '?') prefix = byte;
      else if (byte < '@') prefix = byte;       // a rare kind of code: read it, ignore it
      else state = TEXT, run_code(byte);
      break;
    case TITLE:                                 // window titles and similar: ignored
      if (byte == 7) state = TEXT;
      else if (byte == 27) state = TITLE_ESCAPE;
      break;
    case TITLE_ESCAPE: state = byte == '\\' ? TEXT : TITLE; break;
    case CHARSET: line_drawing = byte == '0'; state = TEXT; break;
    case IGNORE: state = TEXT; break;
  }
}

// --- Programs ------------------------------------------------------------------------

static int type_keys(void) {
  int keys = open(KEYS, O_WRONLY | O_NONBLOCK);
  if (keys < 0) { perror("the terminal on the screen is not running: " KEYS); return 1; }
  struct termios old, raw;
  int terminal = !tcgetattr(0, &old);
  if (terminal) {
    puts("Your keys now go to the phone's screen. Ctrl-] ends this.");
    raw = old;
    cfmakeraw(&raw);
    tcsetattr(0, TCSANOW, &raw);
  }
  char buffer[256];
  ssize_t size;
  while ((size = read(0, buffer, sizeof buffer)) > 0) {
    char *end = terminal ? memchr(buffer, 29, size) : 0;      // 29 is Ctrl-]
    if (write(keys, buffer, end ? end - buffer : size) < 0) break;
    if (end) break;
  }
  if (terminal) tcsetattr(0, TCSANOW, &old), puts("");
  return 0;
}

int main(int argc, char **argv) {
  signal(SIGPIPE, SIG_IGN);
  if (argc == 2 && !strcmp(argv[1], "type")) return type_keys();
  if (argc > 1) { fprintf(stderr, "usage: fbshell [type]\n"); return 2; }

  if (open_screen()) { perror("/dev/fb0"); return 1; }
  if (mkfifo(KEYS, 0600) && errno != EEXIST) { perror(KEYS); return 1; }
  int keys = open(KEYS, O_RDWR | O_NONBLOCK | O_CLOEXEC);     // RDWR: never "end of file"
  if (keys < 0) { perror(KEYS); return 1; }
  reset();

  struct winsize size = {.ws_row = rows, .ws_col = cols};
  pid_t child = forkpty(&shell, 0, 0, &size);
  if (child < 0) { perror("forkpty"); return 1; }
  if (!child) {
    signal(SIGPIPE, SIG_DFL);
    setenv("TERM", "linux", 1);
    setenv("HOME", "/root", 1);
    if (chdir("/root")) perror("/root");
    execl("/bin/sh", "-sh", (char *)0);
    _exit(127);
  }

  struct pollfd wait_for[2] = {{shell, POLLIN, 0}, {keys, POLLIN, 0}};
  for (;;) {
    draw();
    if (poll(wait_for, 2, -1) < 0 && errno != EINTR) break;
    static unsigned char buffer[65536];
    if (wait_for[1].revents & POLLIN) {
      ssize_t got = read(keys, buffer, 1024);
      if (got > 0 && write(shell, buffer, got) < 0) break;
    }
    // Collect output for a moment before drawing, so that a flood of text stays fast.
    for (int round = 0; round < 8; round++) {
      struct pollfd now = {shell, POLLIN, 0};
      if (poll(&now, 1, round ? 2 : 0) <= 0) break;
      ssize_t got = read(shell, buffer, sizeof buffer);
      if (got <= 0) { waitpid(child, 0, 0); return 0; }       // the shell has ended
      for (ssize_t i = 0; i < got; i++) feed(buffer[i]);
    }
  }
  return 1;
}
