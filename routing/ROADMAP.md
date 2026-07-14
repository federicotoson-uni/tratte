# TRATTE — prossimi passi

*Report di stato e pianificazione · 14 luglio 2026*

---

## Dove siamo

Il progetto ha oggi tre corpi di lavoro, in stadi molto diversi di maturità.

**Il motore TRATTE** è chiuso e funzionante. Il caso POLPO è riproducibile end-to-end,
i 9 test passano, la CLI funziona, e il risultato scientifico (trasporto = 20–86% del
manifatturiero contro lo 0.4% dichiarato) è documentato in `FINDING.md` con il paper
di accompagnamento pronto. **Su questo non c'è lavoro urgente**: è il punto fermo da
cui tutto il resto dipende.

**L'estensione routing** (grafo logistico multimodale) è un prototipo funzionante ma
con un difetto noto e non risolto: la geometria delle rotte marittime. Il grafo a
strati, l'A\* scalarizzato e la regola `landmass` funzionano; il mare no.

**La base bibliografica** ha una struttura tematica completa (contaminazione, container,
vincoli modali, LCA) ma è ferma allo stadio qualitativo: mancano i numeri.

---

## Priorità 1 — Chiudere il bug delle rotte marittime

È l'unico blocco *vero* del filone routing: finché il mare taglia la penisola, il motore
non è mostrabile a nessuno.

La soluzione concordata, e non ulteriormente da discutere, è la **tabella di distanze
pre-impostate**. I tentativi di approssimazione geometrica (haversine, waypoint) sono
stati esplorati e scartati: non è un problema di geometria, è un problema di dati.

Il lavoro concreto:

1. Costruire `sea_routes.csv` con le coppie porto–porto principali e la distanza
   marittima reale. Con ~15 scali italiani rilevanti, poche decine di righe coprono
   la quasi totalità del traffico. La tabella è simmetrica: si scrive una riga sola
   e si legge nei due versi.
2. Scrivere `sea_distance(a, b)` che consulta la tabella e ripiega su `haversine` per
   le coppie non coperte, esponendo un **flag** che dichiara quale delle due fonti è
   stata usata (coerente con lo spirito del progetto: le assunzioni si dichiarano,
   non si nascondono).
3. Innestarla al posto della distanza mare in `italy_graph.py`.

Da tenere separato: il *calcolo* ha bisogno solo del numero (la distanza). Il *disegno*
della rotta sulla mappa avrebbe bisogno dei waypoint intermedi. Sono due esigenze
distinte — prima i numeri giusti, il disegno bello viene dopo.

## Priorità 2 — Riallineare il codice Python al prototipo

Nel corso delle iterazioni la demo interattiva del browser ha accumulato due correzioni
che **non sono mai state riportate** in `italy_graph.py`:

- la regola `landmass` (niente archi strada/rail tra masse continentali non connesse —
  la Sardegna esce solo via mare o aria, la Sicilia resta connessa via Messina);
- la gestione dei bacini marittimi.

Finché il motore "vero" e il prototipo divergono, ogni test fatto sull'uno non dice
nulla sull'altro. Va sanato insieme alla Priorità 1, in un'unica passata.

## Priorità 3 — Estrarre i valori numerici dalla letteratura

Questo è il filone che sblocca la *qualità scientifica* del modello, ed è
indipendente dai due precedenti (si può fare in parallelo, o delegare).

Oggi diversi fattori chiave di `tratte.py` sono marcati `INDICATIVE`: le densità
tassabili, la potenza di condizionamento (`COND_KW = 5.0`), i fattori di emissione.
Servono valori da fonti primarie:

| grandezza | dove cercarla |
|---|---|
| soglie di shock (g) e vibrazione | US 6,237,795 (container modulare satelliti); NASA LLIS 1849 |
| range di temperatura e umidità | NASA SSRI Knowledge Base (container Beyond Gravity/RUAG) |
| potenza di condizionamento reale | OSIRIS-REx (arXiv:1704.02517), container sotto spurgo a pressione positiva |
| fattori di emissione | **GLEC v3.2** — da pinnare, è già un TODO esplicito nel `FINDING.md` |
| classi di pulizia | ASTM E2217, ECSS-Q-ST-70-55C, NASA CR-4740 |

Il fattore di condizionamento è il più importante: la sweep di robustezza mostra che è
**la variabile che fa oscillare il risultato via mare dal 7% al 34%** del manifatturiero.
È il singolo numero che merita più fatica di ricerca.

## Priorità 4 — I due TODO aperti sul paper

Dal `FINDING.md`, entrambi dipendono dal team POLPO e non da voi:

- volume reale del container / stowed envelope (dal team strutture–termica);
- conferma della modalità outbound effettiva (aria o mare).

Sono già stati gestiti correttamente con la sweep di sensibilità — quindi **non
bloccano la pubblicazione** — ma trasformerebbero un intervallo in un valore.

---

## Ordine suggerito

```
Priorità 1 + 2  →  insieme, in una sessione (sono lo stesso file)
Priorità 3      →  in parallelo, è ricerca bibliografica
Priorità 4      →  quando il team POLPO risponde
```

Le priorità 1 e 2 sono il lavoro di codice; la 3 è il lavoro scientifico; la 4 è attesa.

---

## Una nota sul metodo

Il rischio ricorrente di questo progetto — e la ragione per cui TRATTE è nato tagliando
via il grafo mondiale — è **affogare nell'infrastruttura prima di produrre un risultato**.
Il filone routing rischia di ripetere lo stesso schema.

Il criterio per non ricascarci: ogni tappa deve finire con qualcosa di *mostrabile*.
La Priorità 1 lo è (una rotta marittima corretta su mappa). L'espansione a UN/LOCODE
mondiale, i database di velocità per Paese, l'ultimo miglio OSM — tutta la lista dello
STEP 1–2 del synopsis originale — **non lo sono**, e vanno tenuti fuori finché il caso
italiano non è chiuso e corretto.

Claude Code è probabilmente lo strumento giusto per le Priorità 1 e 2, dato che sono
modifiche coordinate su più file dello stesso repository.
