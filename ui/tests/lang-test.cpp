// the menu's language lookup (lang.cpp) on the shipped translations: the button names printed on the handheld
// (START, SELECT on the key caps) stay as they are, while other text the code writes in capitals still takes its
// line's translation (lang-test <dir of the .tsv files>; tests/run.sh runs it)
#include "lang.h"
#include <cstdio>
#include <string>
namespace lang = banana::lang;
static int fails;
static void expect(const std::string& got, const std::string& want, const char* what)
{
	if (got != want) { fprintf(stderr, "FAIL %s: \"%s\", not \"%s\"\n", what, got.c_str(), want.c_str()); fails++; }
}
int main(int argc, char** argv)
{
	if (argc < 2) { fprintf(stderr, "usage: lang-test <lang dir>\n"); return 2; }
	const char* langs[] = { "fi", "it", "ru", "zh-cn", "ko" };
	for (const char* code : langs)
	{
		if (!lang::load(argv[1], code, lang::uiParts()) || !lang::active())
		{ fprintf(stderr, "FAIL %s: not loaded\n", code); fails++; continue; }
		std::string c = code;
		// the key caps: the button's name as printed on the device (a chip "START  Settings")
		expect(lang::tr("START"), "START", (c + ": the START key cap").c_str());
		expect(lang::tr("SELECT"), "SELECT", (c + ": the SELECT key cap").c_str());
		// the line itself still translates ("Start" on a button's label)
		expect(lang::tr("Start") == "Start" ? "untranslated" : "translated", "translated", (c + ": Start").c_str());
	}
	// the Files manager's words come with the menu's parts (#404)
	lang::load(argv[1], "zh-cn", lang::uiParts());
	expect(lang::tr("Mark"), "标记", "zh-cn: Files' Mark");
	expect(lang::tr("Unmark"), "取消标记", "zh-cn: Files' Unmark");
	expect(lang::tr("Actions"), "操作", "zh-cn: Files' Actions");
	expect(lang::tr("Folder"), "文件夹", "zh-cn: Files' Folder");
	// (#404) a slot's name may be camelCase: the clipboard's line and the actions' own line are such
	expect(lang::tr("In the clipboard: 1 item. to download, from Card A banana/roms."),
		"剪贴板中：待下载 1 item.，来自 Card A banana/roms。", "zh-cn: the clipboard line's camelCase slot");
	// (the actions' line takes the note after them: a space stands in for an empty one, taken off after; the lead's
	// line takes the actions as its value, so the lead is translated first)
	{
		const std::string actions = "copy, move, rename, delete, unpack, a new folder. B goes up.";
		std::string line = lang::tr("A opens it, Y marks, X: " + actions);
		line = lang::tr(line + " ");
		expect(line, "A 打开，Y 标记，X：复制、移动、重命名、删除、解压、新建文件夹。B 返回上一级。 ", "zh-cn: the actions after the lead");
	}
	// a capitals line with no line of its own still takes the same line's translation in another case (4a67ccc)
	lang::load(argv[1], "fi", lang::uiParts());
	expect(lang::tr("RESUME"), "Jatka", "fi: RESUME (capitals) as Resume");
	expect(lang::tr("Settings"), "Asetukset", "fi: Settings");
	// the durations (#364): the games' time and the Files and Servers pages' times, each one line of its own that a
	// translation's line finds; the units are the ones the same file's other lines use
	struct Dur { const char* code; const char* m; const char* hm; const char* s; const char* min; const char* hmin; };
	const Dur durs[] = {
		{ "zh-cn", "5分", "1时 05分", "5 秒", "5 分钟", "1 小时 5 分钟" },
		{ "zh-hant", "5分", "1時 05分", "5 秒", "5 分鐘", "1 小時 5 分鐘" },
		{ "ru", "5м", "1ч 05м", "5 с", "5 мин", "1 ч 5 мин" },
		{ "fi", "5 min", "1 t 05 min", "5 s", "5 min", "1 h 5 min" },
	};
	for (const Dur& d : durs)
	{
		std::string c = d.code;
		if (!lang::load(argv[1], d.code, { "menu", "settings", "systems" })) { fprintf(stderr, "FAIL %s: not loaded\n", d.code); fails++; continue; }
		expect(lang::tr("5m"), d.m, (c + ": 5m").c_str());
		expect(lang::tr("1h 05m"), d.hm, (c + ": 1h 05m").c_str());
		expect(lang::tr("5 s"), d.s, (c + ": 5 s").c_str());
		expect(lang::tr("5 min"), d.min, (c + ": 5 min").c_str());
		expect(lang::tr("1 h 5 min"), d.hmin, (c + ": 1 h 5 min").c_str());
		expect(lang::tr("Dream"), "Dream", (c + ": a word ending in m").c_str());
	}
	// The regular menu loader must find all four columns of the two Wi-Fi status rows.
	lang::load(argv[1], "ko", lang::uiParts());
	expect(lang::tr("Previous scan"), "이전 검색 결과", "ko: previous Wi-Fi scan");
	expect(lang::tr("Wi-Fi search failed. X searches again."), "Wi-Fi 검색에 실패했어요. X로 다시 검색하세요.", "ko: failed Wi-Fi scan");
	expect(lang::tr("Reorder systems"), "순서 수동 조정", "ko: reorder systems entry and title");
	expect(lang::tr("System order"), "게임기 순서", "ko: reorder systems bottom heading");
	// Duo launcher failure and per-game frontend options must translate through the real four-column loader.
	expect(lang::tr("Game menu unavailable"), "게임 메뉴를 열 수 없어요", "ko: Duo Game menu unavailable");
	expect(lang::tr("The game is still running. Try again."), "게임은 계속 실행 중이에요. 다시 시도하세요.", "ko: Duo The game is still running. Try again.");
	expect(lang::tr("Native Duo Lite display and save ownership is not qualified."), "듀오 라이트의 기본 화면 및 세이브 연동이 아직 검증되지 않았어요.", "ko: Duo Native Duo Lite display and save ownership is not qualified.");
	expect(lang::tr("A qualified upper display and lower touch owner are required."), "검증된 상단 화면 및 하단 터치 환경이 필요해요.", "ko: Duo A qualified upper display and lower touch owner are required.");
	expect(lang::tr("Native Nintendo DS is not qualified on this board."), "이 기기에서는 기본 닌텐도 DS 에뮬레이터가 아직 검증되지 않았어요.", "ko: Duo Native Nintendo DS is not qualified on this board.");
	expect(lang::tr("Audio device is still closing. Try again."), "오디오 장치를 아직 종료하는 중이에요. 다시 시도하세요.", "ko: Duo Audio device is still closing. Try again.");
	expect(lang::tr("GBA DS upper lease or lower owner unavailable."), "GBA DS의 상단 화면 또는 하단 조작 화면을 사용할 수 없어요.", "ko: Duo GBA DS upper lease or lower owner unavailable.");
	expect(lang::tr("Both Nintendo DS displays could not be leased."), "닌텐도 DS의 두 화면을 확보하지 못했어요.", "ko: Duo Both Nintendo DS displays could not be leased.");
	expect(lang::tr("Unable to hand off the upper panel or command pipe."), "상단 화면 또는 게임 제어 연결을 확보하지 못했어요.", "ko: Duo Unable to hand off the upper panel or command pipe.");
	expect(lang::tr("Duo portrait uses lightweight CPU effects, not GLSL presets. Off already uses nearest-neighbour pixels. Unavailable saved effects fall back to Off without deleting your profile."), "듀오의 세로형 패널에는 GLSL 셰이더 대신 가벼운 CPU 효과를 사용해요. 끄기는 최근접 보간을 적용합니다. 저장된 효과를 사용할 수 없더라도 설정을 삭제하지 않고 끄기로 실행합니다.", "ko: Duo Duo portrait uses lightweight CPU effects, not GLSL presets. Off already uses nearest-neighbour pixels. Unavailable saved effects fall back to Off without deleting your profile.");
	expect(lang::tr("Show the measured emulator frame rate when starting the game."), "게임 시작 시 측정된 에뮬레이터 FPS를 표시합니다.", "ko: Duo Show the measured emulator frame rate when starting the game.");
	lang::load(argv[1], "ko", {"bananads"});
	expect(lang::tr("Advanced menu"), "고급 메뉴", "ko: native game menu option");
	lang::load(argv[1], "en", {});
	expect(lang::tr("START"), "START", "en: START");
	expect(lang::tr("5m"), "5m", "en: 5m");
	expect(lang::tr("1h 05m"), "1h 05m", "en: 1h 05m");
	expect(lang::tr("1 h 5 min"), "1 h 5 min", "en: 1 h 5 min");
	if (!fails) fprintf(stderr, "lang-test: all passed\n");
	return fails ? 1 : 0;
}
