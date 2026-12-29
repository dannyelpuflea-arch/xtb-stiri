# Știri live – aplicația ta de piețe și semnale

O aplicație care merge singură, fără Claude:

- **Pagina-aplicație** (o instalezi pe telefon ca o aplicație obișnuită): banda cu prețuri sus,
  știrile pe file (Toate, Semnale, Bursă, Război, Petrol, Companii AI, SUA, România, Favorite) și
  semnalele de cumpărare/vânzare cu scor tehnic + scor din știri, grafic, istoricul semnalelor și
  verificarea pe până la 10 ani.
- **Notificări pe telefon** prin aplicația **ntfy**: rezumatul de dimineață, actualizări din oră în oră
  și închiderea zilei (luni–vineri, 08:00–22:00, ora României).

Totul rulează gratuit pe GitHub: la fiecare 30 de minute adună știrile, prețurile și calendarul economic,
recalculează semnalele și publică pagina.

> ⚠️ Semnalele sunt calcule automate pe indicatori. Nu sunt recomandări personalizate și nu garantează
> nimic. Pagina îți arată cât de bine ar fi mers fiecare semnal pe trecut, ca să le judeci singur.
> Le folosești doar pe contul DEMO, după regula „swing 3–5 zile”.

---

## Pasul 1 – ntfy pe telefon (2 minute)

1. Instalează **ntfy** din App Store sau Google Play.
2. Apasă **+**, scrie numele topicului tău secret (ți l-a dat Claude în chat), server `ntfy.sh`.
3. Permite notificările.

Numele topicului e ca o parolă. Nu-l scrie în niciun fișier din depozit.

## Pasul 2 – depozitul GitHub (5 minute)

1. Intră pe **github.com**, fă-ți cont gratuit sau loghează-te.
2. **+** (sus-dreapta) → **New repository** → nume `xtb-stiri` → alege **Public** → **Create repository**.
   (Public e necesar ca pagina să fie publicată gratuit. Codul și știrile sunt publice, nu conțin nimic
   personal. Topicul ntfy rămâne secret, la pasul 3.)
3. Apasă linkul **uploading an existing file**.
4. Dezarhivează `xtb-stiri.zip` și trage în browser **tot conținutul** folderului `xtb-stiri`
   (inclusiv folderele `.github`, `docs` și `state`).
5. **Commit changes**.

## Pasul 3 – setările (2 minute)

1. **Settings** → **Secrets and variables** → **Actions** → **New repository secret**:
   Name `NTFY_TOPIC`, Secret = numele topicului tău → **Add secret**.
2. **Settings** → **Pages** → la **Source** alege **GitHub Actions**.

## Pasul 4 – prima pornire

1. Fila **Actions** → dacă apare, apasă **I understand my workflows, go ahead and enable them**.
2. Stânga **Stiri live** → dreapta **Run workflow** → la mod alege **dimineata** → **Run workflow**.
3. Prima rulare durează 3–5 minute (descarcă istoricul pe 10 ani). La final:
   - primești pe telefon rezumatul de dimineață;
   - pagina apare la `https://NUMELE-TĂU-GITHUB.github.io/xtb-stiri/` (linkul e și în rularea din Actions,
     la pasul „Publică pagina”, și în fiecare notificare: apasă pe ea).

## Pasul 5 – instalează pagina ca aplicație pe telefon

- **iPhone (Safari):** deschide linkul → butonul **Partajează** → **Adaugă pe ecranul principal**.
- **Android (Chrome):** deschide linkul → meniul **⋮** → **Instalează aplicația** (sau „Adaugă pe ecranul de pornire”).

Iconița „Știri live” apare pe ecran. Aplicația se actualizează singură la fiecare 5 minute cât e deschisă
(datele noi apar din oră în oră) și merge și fără internet, cu ultimele date salvate.

---

## Intervalele (selectorul din fila Semnale)

| Interval | Lumânări | Medii | Verificare | Istoric | Actualizare |
|---|---|---|---|---|---|
| **3–4 zile** (implicit) | zilnice | 10 și 50 de zile | după 4 ședințe | până la 10 ani | o dată pe zi |
| **Zilnic** | zilnice | 50 și 200 de zile | după 20 de ședințe | până la 10 ani | o dată pe zi |
| **H1** | de o oră | 50 și 200 de ore | după 8 ore | 1 an | la 30 de minute |
| **30M** | de 30 de minute | 50 și 200 de lumânări | după 8 lumânări (4 ore) | 60 de zile | la 30 de minute |

Notificările de dimineață folosesc intervalul **3–4 zile**. Cele din oră în oră anunță și semnalele noi
puternice (scor ≥ 75) de pe **H1**. Pe H1 și 30M, un semnal poate avea până la ~30–60 de minute întârziere
(GitHub mai pornește rulările cu întârziere), deci verifică mereu graficul din xStation înainte de o intrare.

## Alertele de semnal puternic

Separat de rezumate, primești o notificare imediat (la cel mult 30 de minute) când apare un **semnal nou
cu scor final de cel puțin 75**, pe oricare interval. Mesajul conține: direcția, scorul, prețul de
referință, **SL și TP** (cu distanțele), raportul 1 : 2, orizontul (swing sau intraday), motivele și
avertismentul dacă urmează o știre importantă. Semnalele cu scor 90+ vin cu prioritate maximă (sunet).

Reguli: doar luni–vineri 08:00–22:00; alertele H1 și 30M se opresc după 21:30 (ultima intrare intraday);
cel mult 5 alerte pe rulare; fiecare semnal o singură dată. La prima pornire nu primești alerte pentru
semnalele care existau deja, doar pentru cele noi.

Le poți schimba în `config.py`, la `ALERTE`: intervalele, pragul de scor, numărul maxim și ora limită.

## Cum se calculează semnalele

- **Scorul tehnic** (−100…100), doar pe lumânări încheiate: tendința față de cele două medii (40 de puncte),
  ieșirea peste maximul / sub minimul intervalului (20), MACD (20), RSI (20).
- Semnalul **pornește la 60** și ține până când scorul **coboară sub 40** (la vânzare la fel, cu minus).
- **Semnal nou** = apărut în ultimele câteva lumânări (3 pe 3–4 zile, 5 pe Zilnic, 6 pe H1 și 30M).
- **Știrile** din ultimele 72 de ore schimbă scorul cu cel mult 30 de puncte. Dacă tonul lor e clar contrar,
  semnalul trece la **Așteaptă**. Știrile singure nu creează semnale.
- **Verificarea pe trecut:** pentru fiecare instrument, aplicația arată cât de des prețul era mai sus
  (sau mai jos) după perioada de verificare a intervalului, comparat cu un moment oarecare. Dacă cele două procente
  sunt apropiate, semnalul nu prea aduce nimic în plus.
- **Pentru DEMO:** SL la 1,5 × ATR(14), TP la 3 × ATR, pe lumânările intervalului ales. Pe H1 și 30M sunt
  poziții intraday, închise până la 22:45. În xStation aplici distanțele pe prețul XTB.

## Întrebări frecvente

**Costă ceva?** Nu. Depozitele publice au minute GitHub Actions nelimitate.

**Vreau alte instrumente sau surse.** Se schimbă în `config.py` (lista `INSTRUMENTE` și `SURSE`).
Sau cere-i lui Claude.

**Lipsește un instrument (de ex. BET sau o acțiune de la BVB).** Yahoo nu are toate simbolurile românești.
Aplicația încearcă și stooq.com ca rezervă. Dacă tot lipsește, instrumentul nu apare până apar date.

**Titlurile sunt în engleză.** Așa vin de la sursele internaționale. Sursele românești (ZF, Profit.ro,
Economica.net, HotNews) apar în română.

**Eroare 429 de la ntfy.** Serverul gratuit limitează mesajele pe adresă IP, iar GitHub folosește adrese
comune. Fă-ți cont gratuit pe ntfy.sh, creează un token și adaugă-l ca secret `NTFY_TOKEN`.

**Opresc aplicația.** Actions → Stiri live → **…** → **Disable workflow**.

**Recalculez semnalele acum.** Actions → Stiri live → Run workflow → bifează „Recalculează semnalele”.
