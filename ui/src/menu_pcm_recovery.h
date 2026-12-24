#pragma once
#include <cerrno>

namespace banana
{
	// The menu's PCM is a disposable, exclusive playback stream. Restore its
	// outer ALSA conversion chain instead of entering alsa-lib's unbounded
	// one-second ESTRPIPE resume loop. At most one prepare before a write
	// makes progress: if a device stays suspended, release it.
	template<class Prepare, class Recover>
	inline int recoverMenuPcm(int error, bool& retriedSuspend, Prepare prepare, Recover recover)
	{
		if (error != -ESTRPIPE) return recover(error);
		if (retriedSuspend) return error;
		retriedSuspend = true;
		return prepare();
	}
}
