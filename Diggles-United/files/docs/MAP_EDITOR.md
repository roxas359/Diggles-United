# Map editor – guide

Build your own multiplayer maps without programming. Runs in your browser, only on this computer.

## Start
- In the **mod manager** click **"Map editor"** in the menu on the left (opens in a new browser tab).
- The editor needs the game folder (the folder that contains `data`). If none is set in the mod manager yet, choose it first in the tab "Settings".

## Controls
| What | How |
|---|---|
| place a building block | click it in the list on the left (filter by world/type or search), then click on the map |
| place several of the same | hold **Shift** while clicking |
| select / move | click a block on the map and drag it |
| delete | **right-click** the block, or select it + **Del** |
| undo | **Ctrl+Z** or ↶ |
| start places | choose the number of players → **"Auto start positions"**, or one by one: type "Start position". To set the player of a start position: click it, then use the field above the map or keys **1–8** |
| show whole map | ⤢ ; zoom with ＋/－ |
| rock walls | switch on **"Draw rock"**, drag on the map = solid rock wall; right-click deletes a wall; Esc ends |
| block magnifier | **double-click** a block: large window with neighbours, grid and the objects the block brings along. Map objects (barrels, enemies, flags) can be placed there on quarter fields. |
| edit block objects | in the magnifier tick **"Edit block objects"**: click mushrooms, stones, barrels, decoration, lights … to change values, drag = move, right-click/Del = delete or restore, "Original" = undo all. Only for this one block of this map. Needs the mod **baustein_aend** (host and players). |
| fine positioning | tick **"Precise alignment (1 tile)"** (group *Grid*, default off): blocks snap to every tile instead of every 4; arrow keys move the selected block by 1 tile (off: 4). Small marks on the selected block show its exits: green = on the digging grid, red = off the grid. |
| objects | type **"Objects"**: flag and drop points (CTF), bomb site / hostage / rescue zone (Counter Wiggles), barrels with content (healing potions, grilled mushrooms, weapons …), items, monsters. Objects must lie inside a block (cave/tunnel), otherwise they are stuck in the earth (the check warns). Drag an object to move it. Objects inside a block move along when the block is dragged, moved with the arrow keys or aligned. |

On the right: name, number of players (2–8), world (jungle/metal/crystal/lava), size, filling, cave share, rock frame.
The **check** shows problems right away (missing/double start places, overlaps, map border).

## Filling
- **none – reliable** (default): the game places exactly your blocks; the rest of the map is solid earth for the dwarves to dig.
- **little … a lot**: the game's map generator also fills free space with random caves and tunnels of the world. It does not find a
  solution for every layout; if it fails, the game automatically uses "none". "Test in game" shows how often it works
  (Diggles must be running).
- "more caves (like campaign)" uses the cave share of the campaign. For big caves, place them yourself as blocks.

## Open tunnel ends
- Every block has exits. If no other block connects there, the tunnel ends abruptly in the game (a hole into black or the sky).
- Tick **"close open tunnel ends"** (default **on**): when saving, the editor adds a small end piece of the world at every free exit.
  If there is no room, the exit stays open and the check says so. Only with filling "none".

## Exits on the digging grid
- Dig markers sit on a 4-tile grid (2 tiles wide). If a block's exit (top/bottom or left/right) lies off this grid, the tunnel in the game
  ends offset between two dig markers. All original maps are on the grid; it mostly happens with mirrored blocks placed or moved by hand.
- **"Check exits"** (group *Grid*) marks such exits red and lists them; the check also warns, and saving warns but still saves.
- **"Align"** moves each affected block by 1–2 tiles where there is room (undo with ↶). If an end piece no longer fits next to a
  neighbour afterwards, move that neighbour with "Precise alignment" and press "Align" again.

## Capture the Flag
Lobby: set "Mode" to "Capture The Flag" – the normal deathmatch maps appear. Every start place already has a flag and a drop point;
with "Objects" you can add more. Rule: grab the enemy flag (walk over it) and bring it to your own flag, which must be at home.

## Peace wall
- Button **"Peace wall"** above the map: drag = new peace wall, click on existing rock = mark/unmark it as peace wall, right-click = delete.
  On the right: **"Peace time"** in minutes (default 60, 1–1440).
- In the game the wall is solid rock at first; after the peace time exactly this wall turns into diggable earth on all PCs. Ticker
  messages at the start, every 10 minutes, every minute in the last 5 minutes, and at the end. Game time counts (pause stops it).
- Only with filling "none". The check also reports blocks under the wall and whether the wall really separates the start places.
- Tick **"Compensate rock offset"** so that rock lies in the game exactly as drawn (recommended for new maps).

## Save and play
- **Save** writes `data/GameScripts/multi_dm_dre_<name>.tcl`.
- Lobby: "Map: fixed" → your map is at the top of the list as "2P Name" (players + name).
- **Only the host needs the file** – the map is sent to everyone at the start.
- Existing maps (also the original maps) can be opened with "Open map …" and changed as a copy.
