#pragma once

#include <algorithm>
#include <array>
#include <cstdint>

namespace banana
{
	struct DuoDisplayTrace {
		enum class View : unsigned { off, pairedHome, pairedLibrary, independentHome, independentLibrary, settings, count };
		static constexpr unsigned ReportsPerViewLane = 4;
		static constexpr unsigned WindowFlips = 30;
		struct Work {
			unsigned composeUs = 0, copyUs = 0, submitUs = 0, sourceDamagePixels = 0;
		};
		struct Sample {
			unsigned flips = 0, gaps = 0, longGap = 0, maxUs = 0, idleIntervals = 0, maxSequenceDelta = 0;
			Work maxWork{};
			std::array<unsigned, 100> bins{};
			unsigned percentile(unsigned percent) const {
				if (!gaps) return 0;
				const unsigned target = (gaps * percent + 99) / 100;
				unsigned seen = 0;
				for (unsigned i = 0; i < bins.size(); ++i)
					if ((seen += bins[i]) >= target) return i + 1;
				return 0;
			}
		};
		struct Lane {
			View pending = View::off, last = View::off;
			uint64_t stamp = 0;
			unsigned sequence = 0;
			Work pendingWork{};
			Sample sample{};
		};
		bool enabled = false;
		View scope = View::off;
		unsigned composeUs = 0;
		std::array<Lane, 2> lanes{};
		std::array<std::array<unsigned, 2>, static_cast<unsigned>(View::count)> reportsByViewLane{};
		unsigned reports = 0;

		void reset() { scope = View::off; composeUs = 0; lanes = {}; }
        // Re-arm only independent Home/Library reports on a bounded user
        // interaction. Preserve the in-flight submission's identity/work.
        void rearmInteraction() {
            if (!enabled) return;
            for (auto view : {View::independentHome, View::independentLibrary})
                reportsByViewLane[static_cast<unsigned>(view)]={};
            for (auto& lane : lanes) {
                lane.last=View::off; lane.stamp=0; lane.sequence=0; lane.sample={};
            }
        }
		bool measuring() const { return enabled && scope != View::off; }
		void submit(unsigned lane, unsigned copyUs=0, unsigned submitUs=0, unsigned damagePixels=0) {
			if (!enabled || lane >= lanes.size()) return;
			auto& s = lanes[lane];
			s.pending = scope;
			s.pendingWork = {composeUs, copyUs, submitUs, damagePixels};
		}
		template<class Report>
		void complete(unsigned lane, uint64_t stampUs, unsigned sequence, Report&& report) {
			if (!enabled || lane >= lanes.size()) return;
			auto& s = lanes[lane];
			const auto view = s.pending;
			s.pending = View::off;
			if (view == View::off || view == View::count || !stampUs) { s = {}; return; }
			// Large idle gaps aren't dropped frames, but retain the observed
			// flips so an occasionally redrawn bottom panel still gets a report.
			const bool same = s.stamp && view == s.last && stampUs > s.stamp;
			if (!same) s.sample = {};
			auto& sample = s.sample;
			sample.flips++;
			auto& max = sample.maxWork;
			max.composeUs = std::max(max.composeUs, s.pendingWork.composeUs);
			max.copyUs = std::max(max.copyUs, s.pendingWork.copyUs);
			max.submitUs = std::max(max.submitUs, s.pendingWork.submitUs);
			max.sourceDamagePixels = std::max(max.sourceDamagePixels, s.pendingWork.sourceDamagePixels);
			if (same) {
				const auto gap = stampUs - s.stamp;
				if (gap >= 100000) sample.idleIntervals++;
				else {
					sample.gaps++;
					sample.longGap += gap >= 25000;
					const auto us = static_cast<unsigned>(gap);
					sample.maxUs = std::max(sample.maxUs, us);
					sample.bins[(us - 1) / 1000]++;
					const unsigned seq = sequence - s.sequence; // permits natural 32-bit wrap
					if (seq <= 20) sample.maxSequenceDelta = std::max(sample.maxSequenceDelta, seq);
				}
			}
			if (sample.flips == WindowFlips) {
				auto& budget = reportsByViewLane[static_cast<unsigned>(view)][lane];
				if (budget < ReportsPerViewLane) { ++budget; ++reports; report(view, lane, sample); }
				sample = {};
			}
			s.stamp = stampUs;
			s.sequence = sequence;
			s.last = view;
		}
	};
}
