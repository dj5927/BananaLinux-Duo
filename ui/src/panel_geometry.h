#pragma once
#include <cstdint>

namespace banana
{
	// KMS sees the electrical mode, not the panel's mounted orientation.
	struct PanelGeometry
	{
		int physicalW = 0, physicalH = 0, rotation = 0;
		constexpr bool sideways() const { return rotation == 90 || rotation == 270; }
		constexpr int logicalWidth() const { return sideways() ? physicalH : physicalW; }
		constexpr int logicalHeight() const { return sideways() ? physicalW : physicalH; }
		constexpr int canvasWidth(int commonHeight) const {
			const int logicalH = logicalHeight();
			return logicalH <= 0 ? 0 : (int)((int64_t(commonHeight) * logicalWidth() + logicalH / 2) / logicalH);
		}
	};
}
