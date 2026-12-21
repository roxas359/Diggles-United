<p align="center"><img src="https://raw.githubusercontent.com/roxas359/Diggles-United/main/bilder/logo.png" width="120" alt="Diggles United"></p>

<h1 align="center">Diggles United</h1>

<p align="center">
Mods, mod manager and multiplayer for <b>Diggles: The Myth of Fenris</b>.<br>
Works with the <b>Steam</b> and the <b>GOG</b> version – both can play together.<br>
Tested on <b>Windows</b> and <b>Linux</b> – also with each other. macOS: untested, should work via Wine.<br>
Playing over the internet needs a free virtual network such as <b>Tailscale</b> or <b>Radmin VPN</b>.
</p>

<p align="center">
<a href="https://github.com/roxas359/Diggles-United/releases/download/v1.1.5/Diggles-United-v1.1.5.zip"><img src="https://img.shields.io/badge/Download-v1.1.5-2ea44f?style=for-the-badge" alt="Download v1.1.5"></a>
&nbsp; <a href="https://github.com/roxas359/Diggles-United/releases">all releases</a>
</p>

<table>
<tr>
<td width="50%"><img src="https://raw.githubusercontent.com/roxas359/Diggles-United/main/bilder/lobby_deathmatch.jpg" alt="Deathmatch lobby"></td>
<td width="50%"><img src="https://raw.githubusercontent.com/roxas359/Diggles-United/main/bilder/koop_lobby.jpg" alt="Co-op campaign lobby"></td>
</tr>
<tr>
<td>Deathmatch lobby</td>
<td>Co-op campaign lobby</td>
</tr>
<tr>
<td width="50%"><img src="https://raw.githubusercontent.com/roxas359/Diggles-United/main/bilder/koop_start.jpg" alt="Co-op campaign start"></td>
<td width="50%"><img src="https://raw.githubusercontent.com/roxas359/Diggles-United/main/bilder/modmanager_mehrspieler.jpg" alt="Mod manager, multiplayer tab"></td>
</tr>
<tr>
<td>Co-op campaign: each player starts on their own clearing (see the minimap bottom left).</td>
<td>Mod manager, multiplayer tab: friends list and open lobbies of your friends.</td>
</tr>
</table>

## Quick start

1. **Download** the ZIP (button above) and unpack it anywhere.
2. **Start** `Diggles-United starten.bat` (Windows – Python is included, nothing to install) or `Diggles-United starten.sh` (Linux, needs Python 3).
   Linux, first start: open a terminal in the unpacked folder and run `bash "Diggles-United starten.sh"`.
   The mod manager opens in your browser and finds the game folder (Steam or GOG).
   Tip: *Settings → Create desktop shortcut* gives you a shortcut with icon (also in the Start menu, can be pinned to the taskbar).
3. Press **Apply** – done. Start the game as usual.

More: `GETTING_STARTED.txt` · online play: `PLAY_WITH_FRIENDS.txt` · map editor: `MAP_EDITOR.md`
(German versions are included as well).

**Windows warning on first start?** The start file is not signed, so Windows SmartScreen may show "Windows protected your PC" –
click "More info" → "Run anyway". Some antivirus programs check the included Python first; that can take a moment.

**Community:** the official Diggles Discord – link in the mod manager (left menu "Discord").

The mod manager changes game files only when you press "Apply" and restores the original game at any time
("Original state"). Savegames are never touched.

## What you get

**Multiplayer**
- Playable online games: Deathmatch, Capture the Flag, Counter Wiggles (incl. hostage mode); AI tribes as opponents
- **Campaign in co-op** for two players (whole story, all worlds, cut-scenes for both); **difficulty selectable** (Standard, Brutal or
  your own values: monster strength, lifespan, starting equipment …)
- **Improved AI:** not perfect, but clearly better than the original – it survives, develops its settlement, equips its dwarves
  and **attacks** (sends raiding squads); style, attitude and expansion can be set per AI slot
- Random maps in several sizes and fillings, eight starter maps (1v1 to 3v3, among them “1v1 Troll” and the 2v2 map “Troll Raid”;
  every map with a flag point at each start place also works as Capture the Flag), peace wall, start-place swapping
- **How you connect:** in your home network, or over the internet through a free virtual network such as
  **Tailscale** or **Radmin VPN** – no port forwarding on the router needed (see `PLAY_WITH_FRIENDS.txt`)
- **Friends list** in the mod manager (like Steam/Discord): see which friends are online, in a lobby or in a game,
  their open lobbies are listed, "Test connection" explains in plain words what is wrong
- Mods are compared automatically when joining – the lobby warns on differences, a friend takes over the host's mods with one click
- **Faction settings** for every player and AI slot: extra start dwarves, tool and weapon packages, experience, brain size,
  lifespan, population target, minimum mood; AI style, attitude and expansion
- Many synchronisation fixes (objects, buildings, storage, farms, doors, fights) and crash fixes for long games
- Save and load multiplayer games together (load lobby)
- **In-game chat:** key C shows a small chat box, Enter to type and send; P pauses the game for everyone
- **All keys at a glance:** in the game press **F1** → "Key assignment"

**Bug fixes**
- All community BugFix mods (DigglesMods, version 1.6.1) plus more than 70 own fixes of the original game: stuck dwarves,
  blocked corridors, storage and farm problems, lift cabins, script errors, crashes …

**Comfort**
- **Fill in earth:** select a dwarf carrying stones and Alt-click into an open tunnel – he fills a square block with earth
  (1 stone per 4 fields), e.g. to close tunnels you no longer need
- **Zoom out further** than in the original game (camera distance up to 6.0 instead of 2.5)
- **Books stacked by skill:** the storage puts a book only on a stack of books with the same skill (sword fighting, two-handed,
  wood, stone …); books that would lower a skill get their own stack
- **Delete all dig markers at once:** Alt + click on the "Delete" button of the dig menu
- Dwarf and production overviews, larger storage, recycling with Alt-click, game statistics ("Recent matches"),
  translated building names, leisure symbols, and more
- **Nicer game clock** with an iron hand (group "Graphics", display only) – generated on your PC from your own game files

**Game rules, values and extras** (each can be switched on/off in the mod manager)
- **Trolls drop their weapons:** when a troll dies, its weapon and shield stay on the ground and can be picked up
- **Armoury:** the complete weapon table (553 values) can be edited in its own table view
- Mood and leisure, monster strength, inheritance and school, mushroom growth
- New items: stone door, power potion, IQ potion, wheelbarrow, long crystal ladder, rare resource recipes,
  dragon baby options, King Ragnar and Queen Lagertha
- Training dummy (combat training building) – included, **off by default**

**Tools**
- Mod manager with a simple view (switches by topic) and an expert view, languages English / German / Polish
- Map editor for own multiplayer maps (building blocks, mirroring, fillings, peace wall)
- "Check for updates" button (asks GitHub only after you agree, sends nothing about you)
- Bug reports: mod manager → "Pack bug report" → "Send report"

## License

GPL-3.0 (see `LICENSE`). Contains converted community mods from github.com/DigglesMods (GPL-3; original license and
readme next to each mod as `original_LICENSE` / `original_README.md`). The mods contain short excerpts of the original game scripts as
search anchors; the game itself is not included – you need your own copy. Diggles/Wiggles is a trademark of its respective owners;
this is an unofficial fan project.

## Known issues

- **Co-op campaign:** for the second player (guest), cutscenes are sometimes not smooth.
- **Co-op campaign:** water (e.g. the water puzzle in the jungle) is calculated by each PC itself; for the guest it can stand still or look
  different from the host's (or be missing).
- So far only a few full rounds have been played – further bugs cannot be ruled out. Please report them
  (mod manager → "Bug report" → "Send report").

<details><summary>Deutsch / Polski</summary>

**Was drin ist:** Mehrspieler (Deathmatch, Capture the Flag, Counter Wiggles, Koop-Kampagne), acht Starter-Karten (u. a. „Troll Raid“; jede Karte mit Abgabepunkten taugt auch für CTF),
**verbesserte KI** (nicht perfekt, aber deutlich besser: überlebt, entwickelt sich, rüstet ihre Zwerge aus und greift mit Kampftrupps an; Stil, Haltung und Ausbau je Platz wählbar),
Schwierigkeit der Kampagne wählbar, alle Tasten im Spiel unter F1, über 70 eigene Fehlerbehebungen,
Komfort-Funktionen, Modmanager (Deutsch/Englisch/Polnisch) und Karteneditor.

**Co w środku:** multiplayer (Deathmatch, Capture the Flag, Counter Wiggles, kampania kooperacyjna), osiem map startowych (m.in. „Troll Raid”; każda mapa z punktami zwrotu flagi nadaje się też do CTF),
**ulepszona SI** (nie idealna, ale wyraźnie lepsza: przeżywa, rozwija się, wyposaża krasnali i atakuje oddziałami; styl, postawa i rozbudowa do wyboru dla każdego miejsca),
wybór poziomu trudności kampanii, wszystkie klawisze w grze pod F1, ponad 70 własnych poprawek błędów,
funkcje wygody, menedżer modów (niemiecki/angielski/polski) i edytor map.

**Bekannte Probleme:** In der Koop-Kampagne laufen die Zwischensequenzen beim zweiten Spieler (Gast) teilweise nicht flüssig. Wasser (z. B. das Wasserrätsel im Urwald) rechnet jeder PC selbst – beim Gast kann es stillstehen, fehlen oder anders aussehen als beim Host.
Bisher wurden erst wenige ganze Runden gespielt – weitere Fehler sind nicht ausgeschlossen. Bitte melden (Modmanager → „Fehlerbericht“ → „Bericht senden“).

**Znane problemy:** W kampanii kooperacyjnej przerywniki filmowe u drugiego gracza (gościa) czasem nie są płynne. Wodę (np. zagadkę wodną w puszczy) każdy komputer liczy sam – u gościa może stać w miejscu, nie być widoczna lub wyglądać inaczej niż u hosta.
Do tej pory rozegrano tylko kilka pełnych rund – dalsze błędy nie są wykluczone. Prosimy je zgłaszać (menedżer → „Raport błędu” → „Wyślij raport”).
</details>
