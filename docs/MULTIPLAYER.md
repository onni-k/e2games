# Playing with phones – a plan

Not built yet. This is how several people could play one game together, each with
their own phone: the TV shows the table, every phone shows that player's own cards.

## How it looks

1. A game (for example Last Card) is started on the receiver and "Play with phones" chosen.
2. The TV shows a QR code with the address `http://<receiver>/e2games` and a four-digit code.
3. Each player opens the address in the phone's browser, types the code and a name.
4. The phone shows the player's own cards and whose turn it is; on their turn they play from the phone.
5. Free seats are taken by the computer, as now.

## How it works

- **Address `/e2games`:** OpenWebif (port 80, no login by default) lets plugins add a page of their
  own with `addExternalChild()` from `Plugins.Extensions.WebInterface.WebChilds.Toplevel` (the hook
  that OpenWebif makes in `pluginshook.src`). It has to be called when the receiver starts, before
  OpenWebif builds its pages, so E2games needs a small session-start hook; the games themselves
  still load only when they are played. AutoTimer and FanControl use the same hook.
- **Without OpenWebif**, or with its login switched on, E2games can open a small server of its own
  (`twisted.web`, `reactor.listenTCP`) on a port of its own, for example `http://<receiver>:8088`.
- **One thread:** the web server of enigma2 (Twisted) runs in the same main loop as the screens, so
  the requests can read and change the game directly, without threads or locks.
- **The phone page:** one light HTML page with a little JavaScript, served by the plugin. The name
  and a random token are kept in a cookie, so a phone that reloads keeps its seat.
- **Updates without delay:** long polling – the phone asks, the receiver answers when something
  has changed (`NOT_DONE_YET` with a deferred answer). No WebSocket library is needed, and a few
  phones are no load even for a Vu+ Duo2.
- **Pictures:** the cards are SVG already; the plugin can serve them from the packs to the browser.
- **QR code:** a small pure-Python encoder (for example qrcodegen by Project Nayuki, MIT licence,
  which fits GPL-3.0-or-later), drawn on the TV as an SVG of squares.
- **The code** of four digits keeps other devices of the network out of a game by mistake.

## The engines

Now player 0 is the person and players 1.. are the computer. The rules already work by player
number (hands, turns, legal moves), so the change is mostly in the screens: on a seat that belongs
to a phone the screen waits for the phone's move instead of asking the computer. A common module
(for example `remote.py`) would keep the seats, names, tokens and the waiting phones, and each game
says what a phone sees (its own hand, the table, whose turn) and which moves it may send.

## Games that fit

- **Hidden cards or tiles:** Last Card, Mau-Mau, Rummy, Skat, Schafkopf, Domino, Word Tiles
- **Of their own kind:** Sea Battle (the own fleet on the phone), Quiz (everyone answers on the
  phone, the quickest gets the points)
- **Board games** (Ludo, Halma, Five Dice, ...) work too, with the phone as a remote control only

## Limits

- The phones must be in the same network as the receiver; a guest network that keeps devices
  apart blocks it.
- Plain HTTP – fine at home, not meant for the internet.
- OpenWebif differs a little between images: the hook has to be tested on OpenViX and openATV.

## First step

One game first, Last Card: joining by QR code, names, the own cards and the turn on the phone, the
computer on the free seats. Then the other card games and the quiz on the same common module.
