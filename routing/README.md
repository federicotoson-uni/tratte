# TRATTE — estensione routing multimodale

*Pacchetto di consegna · 14 luglio 2026 · J. Coccimiglio*

Prototipo funzionante di un motore di **routing logistico multimodale** costruito
sopra il motore TRATTE esistente. Non sostituisce nulla: **riusa `tratte.py` senza
modificarlo**.

---

## L'idea in una riga

Oggi TRATTE *prezza* un percorso che gli viene dato. Questa estensione lo *trova*.

Il ponte fra i due e' che **`tratte.leg()` diventa la funzione-peso dell'arco** di un
grafo logistico: l'algoritmo di ricerca non sa nulla di CO2 o navi, sa solo concatenare
archi minimizzando un numero, e TRATTE e' cio' che per ogni arco produce quel numero.

## Architettura

**Grafo a strati.** Uno stato di ricerca e' `(nodo, modalita')`, non `nodo`. Esistono
due tipi di arco:

- *trasporto*: `(A, m) -> (B, m)` — peso calcolato da `tratte.leg()`;
- *trasbordo*: `(A, m1) -> (A, m2)` — cambio modalita' nello stesso nodo, con penale
  di tempo e costo.

Cosi' il multimodale **emerge dalla ricerca** invece di essere scritto a mano: e' A\*
che decide quando conviene salire e scendere fra i layer.

**Scalarizzazione.** Dijkstra/A\* sono mono-obiettivo, TRATTE e' tri-obiettivo
(costo/tempo/CO2). I tre obiettivi vengono collassati in un unico peso d'arco tramite
`tratte.scalarize()` — la funzione esiste gia'. Campionando A\* su piu' vettori di pesi
(verde / veloce / economico) si ottiene un'approssimazione del fronte di Pareto a basso
costo computazionale.

**Euristica ammissibile.** A\* usa: distanza in linea d'aria x il tasso *minimo* per km
fra tutte le modalita'. Il minimo garantisce di non sovrastimare mai il costo residuo,
condizione necessaria perche' A\* resti ottimale.

*Nota:* il termine di condizionamento clean-room dipende dal tempo totale di transito,
ma essendo `kW x tempo` e il tempo additivo, si scompone arco per arco senza rompere
l'ottimalita' della ricerca. Un eventuale costo NON additivo (es. penale se il viaggio
supera N giorni) la romperebbe e andrebbe gestito a parte.

## File

| file | ruolo |
|---|---|
| `italy_graph.py` | grafo a strati + A\* scalarizzato. **Il cuore.** |
| `italy_logistics_nodes.csv` | 30 nodi curati: 16 porti, 6 aeroporti cargo, 8 interporti |
| `geo.py` | haversine, fattori di detour, parser coordinate UN/LOCODE |
| `sea_routes.py` + `sea_routes.csv` | distanze marittime: tabella + fallback dichiarato |
| `run_italy_demo.py` | demo: 3 rotte x 3 priorita' |
| `tratte.py` | **copia invariata** del motore esistente |

```bash
python3 run_italy_demo.py
```

## Cosa e' validato

- Il multimodale emerge davvero: es. Cagliari->Malpensa produce `mare -> trasbordo ->
  strada` senza che nessuno l'abbia imposto.
- La **regola landmass** funziona: strada e ferro esistono solo fra nodi collegati via
  terra. La Sardegna esce solo via mare/aria; la Sicilia resta connessa via Messina.
  (Senza questa regola il motore mandava un camion da Cagliari a Milano *attraverso il
  Tirreno* — era il primo bug trovato.)
- Sulle rotte continentali il motore preferisce quasi sempre il **ferro**, e l'aereo
  domestico non vince mai: entrambi coerenti con la realta' del trasporto merci italiano.

## Cosa NON e' validato — il lavoro aperto

### 1. Distanze marittime — RISOLTO in v1.1.0

Era il blocco: `haversine` fra due porti e' una retta che attraversa la terraferma
(Cagliari->Trieste in linea d'aria taglia la penisola; la rotta vera gira attorno allo
stivale). Approssimare con waypoint e' stato provato e scartato: non e' un problema di
geometria, e' un problema di dati.

**Ora `sea_routes.csv` e' popolato** (105/120 coppie) da `gen_sea_routes.py`, che calcola
la rotta marittima reale attorno alla terraferma sulla rete open **MARNET** via il
pacchetto `searoute` (port Python del SeaRoute di Eurostat; Apache-2.0, offline, nessuna
API — da non confondere con l'API commerciale omonima `searoutes.com`, a pagamento). E' un
**dev-tool** come openpyxl: il runtime resta stdlib-only e legge solo il CSV statico.

Caveat dichiarato nel generatore: MARNET e' una griglia **grossolana** -> distanza da
"visualizzazione", non da navigazione. Qualche porto aggancia male al nodo di rete:
**Savona e' esclusa** (usciva Genova-Savona ~280 km per due porti a 40 km) e ricade sulla
stima haversine dichiarata. Le tratte lunghe che attraversano terra — le uniche che
haversine sbagliava di brutto — sono giuste. Adeguato per la LCA come ordine di grandezza;
per precisione vera servono tavole porto-porto pubblicate (NGA Pub 151) o un'API AIS.

Impalcatura del fallback (invariata) in `sea_routes.py`:
- `sea_distance(a, b, ...)` -> `(km, source)`;
- `source="table"` se la coppia e' in `sea_routes.csv` (distanza reale searoute);
- `source="estimate"` se non c'e' -> ripiega su haversine **e lo dichiara**;
- `coverage()` dice quante coppie mancano.

### 2. Ultimo miglio

I nodi sono terminal, non fornitori. Collegare un fornitore reale (un capannone a un
indirizzo) al terminal piu' vicino oggi non e' gestito. Soluzione pragmatica: trattare
origine/destinazione come coordinate libere e generare al volo un arco stradale verso i
k terminal piu' vicini. Un grafo stradale vero (OSM/OSRM) e' un passo successivo.

### 3. Parametri per-arco

`tratte.leg()` legge tuttora i fattori da tabelle **globali** per modalita' (`EF`,
`SPEED`, `RATE`). Nel mondo-grafo la velocita' di un camion in Germania non e' quella in
Sudafrica. Il refactor abilitante e' far si' che **sia l'arco a portarsi dietro i propri
parametri**, invece di pescarli da una costante globale. Modifica piccola, ma e' quella
che disaccoppia il modello di costo (TRATTE) dai dati (il grafo) e apre la strada
all'espansione internazionale.

## Il criterio di metodo

Il rischio ricorrente e' **affogare nell'infrastruttura prima di produrre un risultato** —
la stessa ragione per cui TRATTE era nato tagliando via il grafo mondiale del progetto
originale.

Suggerimento: tenere fuori l'espansione mondiale (UN/LOCODE globale, database di velocita'
per Paese, ultimo miglio OSM) finche' il caso italiano non e' chiuso e corretto. Ogni tappa
deve finire con qualcosa di *mostrabile*.

**Un aggancio interessante:** la catena inbound di POLPO e' in gran parte italiana, e in
`run_polpo.py` i percorsi sono scritti a mano nel CSV (`camion+treno`, `10+750`). Il grafo
italiano permetterebbe di far *emergere* quegli stessi percorsi automaticamente — e quindi
di **validare il motore contro una verita' di riferimento** invece che contro il nulla.
