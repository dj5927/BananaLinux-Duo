/* SPDX-License-Identifier: MIT */
#pragma once
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl3.h>
#include <stdint.h>

struct portrait {
    EGLDisplay display;
    EGLSurface surface;
    EGLContext owner, render;
    GLuint program, texture, fb[2], rb[2];
    int width, height;
};

/* Bind to one pair of linear XRGB8888 buffers belonging to the leased upper panel.
 * Borrow the fds only for this call. Do not reuse across a mode or surface change. */
int portrait_open(struct portrait *p, const int fds[2], const int strides[2]);
int portrait_draw(struct portrait *p, unsigned back);
int portrait_close(struct portrait *p);
