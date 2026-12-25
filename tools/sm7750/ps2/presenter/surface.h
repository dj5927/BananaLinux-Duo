static int copy_rgba(SDL_Surface *surface,const void *pixels,int w,int h){
    if(!surface || !pixels || !((w==640 && h==360)||(w==960 && h==540)) ||
       surface->w!=w || surface->h!=h || surface->format->format!=SDL_PIXELFORMAT_RGB888 ||
       surface->pitch<w*4 || SDL_MUSTLOCK(surface))return -1;
    return SDL_ConvertPixels(w,h,SDL_PIXELFORMAT_RGBA32,pixels,w*4,
                             SDL_PIXELFORMAT_RGB888,surface->pixels,surface->pitch);
}
