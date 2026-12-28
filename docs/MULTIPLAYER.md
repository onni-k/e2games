# Playing with phones

Built in 1.0 (`src/E2games/remote.py`, `src/E2games/qr.py`, `src/E2games/seats.py`). Several people play one game
together, each with their own phone: the TV shows the table; in the card games every phone shows that player's own
cards, in the other games a phone is the remote control of its seat on its turn.

## How it looks

1. A game is started on the receiver and YELLOW (new game) pressed: the screen of the seats.
2. The TV shows the seats, a QR code with the address `http://<receiver>/e2games` and a four-digit code.
3. Each player opens the address in the phone's browser, types the code and a name. The phone takes seat 1, or the
   next seat without a phone, and shows buttons to move to another seat.
4. OK on the remote control starts the game. The phone shows whose turn it is; on its turn the phone plays: with
   the arrows and OK (Darts and Rope Swing: held down), or with its own cards (Last Card, Seven of Clubs, Black Maria).
5. The other seats are the remote control or the computer, as chosen on the TV.

## The seats in the code

- `seats.Plan(low, high, default, kinds, first, phones, hold, extra)`: how many players, what a seat may be.
- A game screen with the mixin `seats.Seats` gives `seatPlan()`, `useSeats(kinds)` and `turnSeat()`, calls
  `startSeats()` when it starts (the table for the phones) and `openSeats()` for a new game. The seats are kept in the
  settings of the game (`"seats": ["remote", "computer", "phone", ...]`); older settings are turned into seats.
- The usual view of a phone shows the message and status of the screen and a pad; `phoneAct()` calls the action of
  the screen's ActionMaps for that key (`ok`, `left`, ...), only on the turn of that seat. Games with cards give
  `phoneView()` / `phoneAct()` of their own (`handseats.HandSeats`).
- Every half second the views of the seated phones are compared, and the phones are told when one has changed.

## How it works

- **Address `/e2games`:** OpenWebif (port 80, no login by default) keeps its web server in
  `Plugins.Extensions.OpenWebif.httpserver.site`; when a game for phones starts, E2games adds its page
  to the root of that server (`putChild`), so no start-up hook is needed. (Plugins can also use
  `addExternalChild()`, but only before OpenWebif builds its pages when the receiver starts.)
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

## Next

The other card games and the quiz on the same module: a game gives `view(seat)` and `act(seat, action)`
and calls `changed()` (see the top of `remote.py` and `lastcard.py`).
