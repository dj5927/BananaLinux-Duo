#pragma once
#include <algorithm>
#include <cstdint>
#include <cstddef>
#include <cstring>
#include <cstdlib>
#include <vector>

namespace banana
{
	struct ScanoutRect { int x0, y0, x1, y1; };

	// Fit a logical canvas into a native panel, with clockwise rotation and black borders.
	inline size_t fitScanout(uint8_t* dst, size_t pitch, int width, int height, int rotation,
		const uint32_t* src, int sw, int sh, const ScanoutRect* changed = nullptr, bool liteVector = false)
	{
		bool sideways = rotation == 90 || rotation == 270;
		int ow = sideways ? height : width, oh = sideways ? width : height;
		int fw = ow, fh = (int)((int64_t)ow * sh / sw);
		if (fh > oh) { fh = oh; fw = (int)((int64_t)oh * sw / sh); }
		// Rounded logical widths (1707x960 -> 1920x1080) need one common
		// scale. Scaling X by 1707/1920 but Y by 960/1080 changes which
		// dither columns get duplicated partway across the panel: a bright seam.
		const bool uniformScale = std::abs(fw - ow) <= 1 && std::abs(fh - oh) <= 1 &&
			std::abs((int64_t)sw * oh - (int64_t)sh * ow) * 1000 <= (int64_t)sh * ow;
		if (uniformScale) { fw = ow; fh = oh; }
		fw = std::max(fw, 1); fh = std::max(fh, 1);
		int left = (ow - fw) / 2, top = (oh - fh) / 2;
		auto sourceX = [&](int at, int span) {
			return std::min(sw - 1, (int)((int64_t)at * (uniformScale ? sh : sw) / (uniformScale ? oh : span)));
		};
		std::vector<int> columns(width, -1), rows(height, -1);
		for (int x = 0; x < width; x++)
		{
			int at = rotation == 90 || rotation == 180 ? width - 1 - x : x;
			at -= sideways ? top : left;
			int span = sideways ? fh : fw;
			if (at >= 0 && at < span)
				columns[x] = sideways ? (int)((int64_t)at * sh / span) * sw : sourceX(at, span);
		}
		for (int y = 0; y < height; y++)
		{
			int at = rotation == 180 || rotation == 270 ? height - 1 - y : y;
			at -= sideways ? left : top;
			int span = sideways ? fw : fh;
			if (at >= 0 && at < span)
				rows[y] = sideways ? sourceX(at, span) : (int)((int64_t)at * sh / span) * sw;
		}
		int x0 = 0, y0 = 0, x1 = width, y1 = height;
		if (changed)
		{
			// The caller already initialized the whole buffer with this geometry;
			// inverse nearest-neighbor spans only touch pixels mapped to damage.
			// The original forward sampling/rounding is shared with the full copy.
			auto span = [sw](const std::vector<int>& map, bool sourceY, int lo, int hi, int& begin, int& end)
			{
				begin = (int)map.size(); end = 0;
				for (size_t i = 0; i < map.size(); ++i)
				{
					if (map[i] < 0) continue;
					int at = sourceY ? map[i] / sw : map[i];
					if (at >= lo && at < hi) { begin = std::min(begin, (int)i); end = (int)i + 1; }
				}
			};
			span(columns, sideways,
				sideways ? changed->y0 : changed->x0, sideways ? changed->y1 : changed->x1, x0, x1);
			span(rows, !sideways,
				sideways ? changed->x0 : changed->y0, sideways ? changed->x1 : changed->y1, y0, y1);
			if (x0 >= x1 || y0 >= y1) return 0;
		}
        if (rotation == 270 && width == 1080 && height == 1920 && sw == 1707 && sh == 960 && uniformScale)
        {
            // Duo Lite's WC dumb BO is much slower than cached RAM. Fill a
            // cached band with small, source-local tiles, then stream each
            // complete damaged physical row only once (including narrow damage).
            // Four full-width rows fit the little A73 data cache better.
            // Exact uniform fit admits all row/column indices; no per-pixel border branch.
            constexpr int bandH = 4, tileW = 32;
            const int span = x1 - x0;
            static thread_local std::vector<uint32_t> band;
            band.resize(size_t(span) * bandH);
            for (int by = y0; by < y1; by += bandH) {
                const int ny = std::min(bandH, y1-by);
                int firstScalar=x0;
                if(liteVector && ny==4){
                    // Four source-column samples by four source rows, then
                    // transpose into four contiguous cached physical rows.
                    // The exact nearest-neighbor indices (including duplicated
                    // 8:9 samples) are shared with the scalar path below.
                    using V=uint32_t __attribute__((vector_size(16)));
                    const int r0=rows[by], r1=rows[by+1], r2=rows[by+2], r3=rows[by+3];
                    const bool contiguous=r1==r0-1 && r2==r0-2 && r3==r0-3;
                    auto gather=[&](int x){
                        const uint32_t* row=src+columns[x];
                        if(contiguous){V v;std::memcpy(&v,row+r3,sizeof v);return __builtin_shufflevector(v,v,3,2,1,0);}
                        return V{row[r0],row[r1],row[r2],row[r3]};
                    };
                    int prev=-1;V prior{};
                    auto take=[&](int x){int at=columns[x];if(at!=prev){prior=gather(x);prev=at;}return prior;};
                    for(int x=x0;x+4<=x1;x+=4){
                        V a=take(x),b=take(x+1),c=take(x+2),d=take(x+3);
                        V ab0=__builtin_shufflevector(a,b,0,4,1,5),ab1=__builtin_shufflevector(a,b,2,6,3,7);
                        V cd0=__builtin_shufflevector(c,d,0,4,1,5),cd1=__builtin_shufflevector(c,d,2,6,3,7);
                        V out[4]={__builtin_shufflevector(ab0,cd0,0,1,4,5),__builtin_shufflevector(ab0,cd0,2,3,6,7),
                                  __builtin_shufflevector(ab1,cd1,0,1,4,5),__builtin_shufflevector(ab1,cd1,2,3,6,7)};
                        for(int y=0;y<4;y++)std::memcpy(band.data()+size_t(y)*span+x-x0,&out[y],sizeof(V));
                        firstScalar=x+4;
                    }
                }
                for (int bx = firstScalar; bx < x1; bx += tileW) {
                    const int nx = std::min(tileW, x1-bx);
                    for (int x = bx; x < bx+nx; ++x) {
                        const int col = columns[x];
                        const uint32_t* srcRow = src + col;
                        for (int y=0; y<ny; ++y)
                            band[size_t(y)*span+x-x0] = srcRow[rows[by+y]];
                    }
                }
                for (int y=0; y<ny; ++y)
                    std::memcpy(dst+size_t(by+y)*pitch+size_t(x0)*4,
                        band.data()+size_t(y)*span,size_t(span)*4);
            }
            return size_t(span)*(y1-y0);
        }
		if (sideways && x1 - x0 >= 64 && y1 - y0 >= 32)
		{
			// Individual stores to a write-combined scanout buffer are expensive,
			// and walking a whole source column evicts useful neighboring pixels.
			// Transform a bounded cache tile, then copy contiguous physical spans.
			constexpr int tileW = 64, tileH = 32;
			uint32_t tile[tileH][tileW];
			for (int by = y0; by < y1; by += tileH)
			for (int bx = x0; bx < x1; bx += tileW)
			{
				const int nx = std::min(tileW, x1 - bx), ny = std::min(tileH, y1 - by);
				if (columns[bx] >= 0 && columns[bx + nx - 1] >= 0 &&
					rows[by] >= 0 && rows[by + ny - 1] >= 0)
				{
					for (int x = 0; x < nx; x++)
					{
						const auto* col = src + columns[bx + x];
						for (int y = 0; y < ny; y++) tile[y][x] = col[rows[by + y]];
					}
				}
				else
					for (int x = 0; x < nx; x++)
					{
						const int col = columns[bx + x];
						for (int y = 0; y < ny; y++)
						{
							const int row = rows[by + y];
							tile[y][x] = row >= 0 && col >= 0 ? src[(size_t)col + row] : 0;
						}
					}
				for (int y = 0; y < ny; y++)
					std::memcpy(dst + (size_t)(by + y) * pitch + (size_t)bx * 4, tile[y], (size_t)nx * 4);
			}
			return (size_t)(x1 - x0) * (y1 - y0);
		}
		for (int y = y0; y < y1; y++)
		{
			auto row = reinterpret_cast<uint32_t*>(dst + (size_t)y * pitch);
			for (int x = x0; x < x1; x++)
				row[x] = rows[y] >= 0 && columns[x] >= 0 ? src[(size_t)rows[y] + columns[x]] : 0;
		}
		return (size_t)(x1 - x0) * (y1 - y0);
	}
}
