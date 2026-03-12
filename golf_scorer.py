"""Golf-lyöntilaskuri tasoitusjärjestelmällä.

Tukee slope- ja course rating -laskentaa WHS-standardin mukaisesti
(World Handicap System).
"""

# --- VAKIOT ---
# Suurin sallittu lyöntimäärä per reikä
MAX_STROKES_PER_HOLE = 10

# WHS-järjestelmän vertailuslope (maailmanlaajuinen standardi)
STANDARD_SLOPE = 113


def add_stroke(scorecard: dict, hole: int, strokes: int) -> dict:
    """Lisää lyönnit yhdelle reijälle tuloskorttiin.

    Args:
        scorecard: Tuloskortti-sanakirja, jonka avaimet ovat reikänumeroita
            (int) ja arvot lyöntimääriä (int).
        hole: Reikänumero välillä 1–18.
        strokes: Lyöntimäärä välillä 1–MAX_STROKES_PER_HOLE.

    Returns:
        Päivitetty tuloskortti-sanakirja.

    Raises:
        ValueError: Jos reikänumero ei ole välillä 1–18.
        ValueError: Jos lyöntimäärä ei ole positiivinen kokonaisluku
            tai ylittää MAX_STROKES_PER_HOLE.
    """
    # Tarkistetaan että reikänumero on järkevä (1-18)
    if not isinstance(hole, int) or hole < 1 or hole > 18:
        raise ValueError(
            f"Reikänumeron pitää olla 1-18, sait: {hole}"
        )

    # Tarkistetaan että lyöntimäärä on järkevä
    if not isinstance(strokes, int) or strokes < 1:
        raise ValueError(
            f"Lyöntimäärän pitää olla positiivinen "
            f"kokonaisluku, sait: {strokes}"
        )

    # Tarkistetaan ettei lyöntimäärä ylitä maksimia
    if strokes > MAX_STROKES_PER_HOLE:
        raise ValueError(
            f"Lyöntimäärä ei voi ylittää "
            f"{MAX_STROKES_PER_HOLE}, sait: {strokes}"
        )

    # Tallennetaan lyönnit tuloskorttiin
    scorecard[hole] = strokes
    return scorecard


def calculate_playing_handicap(
    handicap_index: float,
    slope: int,
    course_rating: float,
    par: int,
) -> int:
    """Laske pelaajan todellinen tasoitus tietylle kentälle.

    Käyttää virallista WHS-kaavaa:
    Playing Handicap = Handicap Index × (Slope / 113) + (Course Rating − Par)

    Args:
        handicap_index: Pelaajan handicap-indeksi välillä 0–54.
        slope: Kentän slope-arvo välillä 55–155.
        course_rating: Kentän course rating välillä 60–80.
        par: Kentän kokonaispar välillä 60–80.

    Returns:
        Pelaajan playing handicap pyöristettynä lähimpään kokonaislukuun.

    Raises:
        TypeError: Jos handicap_index ei ole numeerinen arvo.
        ValueError: Jos jokin parametreista on sallitun vaihteluvälin
            ulkopuolella tai väärää tyyppiä.
    """
    # Tarkistetaan handicap index (WHS:ssä max on +54)
    if not isinstance(handicap_index, (int, float)):
        raise TypeError(
            f"Handicap indeksin pitää olla luku, "
            f"sait: {type(handicap_index)}"
        )
    if handicap_index < 0 or handicap_index > 54:
        raise ValueError(
            f"Handicap index pitää olla välillä 0-54, "
            f"sait: {handicap_index}"
        )

    # Tarkistetaan slope (virallinen vaihteluväli on 55-155)
    if not isinstance(slope, int) or slope < 55 or slope > 155:
        raise ValueError(
            f"Slope pitää olla välillä 55-155, sait: {slope}"
        )

    # Tarkistetaan course rating (järkevä vaihteluväli)
    if (
        not isinstance(course_rating, (int, float))
        or course_rating < 60
        or course_rating > 80
    ):
        raise ValueError(
            f"Course rating pitää olla välillä 60-80, "
            f"sait: {course_rating}"
        )

    # Tarkistetaan par (normaali kenttä on par 68-74)
    if not isinstance(par, int) or par < 60 or par > 80:
        raise ValueError(
            f"Par pitää olla välillä 60-80, sait: {par}"
        )

    # Lasketaan playing handicap WHS-kaavalla ja pyöristetään
    playing_handicap = (
        handicap_index * (slope / STANDARD_SLOPE) + (course_rating - par)
    )
    return round(playing_handicap)


def calculate_score_vs_par(strokes: int, par: int) -> int:
    """Laske tulos suhteessa pariin yhdellä reiällä.

    Args:
        strokes: Reiällä käytetty lyöntimäärä (vähintään 1).
        par: Reiän par-arvo välillä 3–6.

    Returns:
        Lyöntimäärä vähennettynä parilla. Negatiivinen arvo tarkoittaa
        alle parin (esim. birdie = -1), nolla tarkoittaa paria ja
        positiivinen arvo tarkoittaa yli parin (esim. bogey = +1).

    Raises:
        ValueError: Jos par ei ole välillä 3–6.
        ValueError: Jos strokes ei ole positiivinen kokonaisluku.
    """
    # Tarkistetaan par (reikäkohtainen par on 3-6)
    if not isinstance(par, int) or par < 3 or par > 6:
        raise ValueError(
            f"Par pitää olla välillä 3-6, sait: {par}"
        )

    # Tarkistetaan lyöntimäärä
    if not isinstance(strokes, int) or strokes < 1:
        raise ValueError(
            f"Lyöntimäärän pitää olla positiivinen "
            f"kokonaisluku, sait: {strokes}"
        )

    # Yksinkertainen vähennyslasku: lyönnit miinus par
    return strokes - par


def classify_hole_score(score_vs_par: int) -> str:
    """Muunna numeerinen tulos golfterminologiaksi.

    Esimerkki: -1 = Birdie, 0 = Par, +1 = Bogey.

    Args:
        score_vs_par: Tulos suhteessa pariin kokonaislukuna.

    Returns:
        Golftermi merkkijonona, esimerkiksi ``"Birdie"`` tai ``"Bogey"``.
        Arvot −4 tai alle palauttavat ``"Condor"`` ja arvot +4 tai yli
        palauttavat ``"Very High Score"``.

    Raises:
        TypeError: Jos score_vs_par ei ole kokonaisluku.
    """
    if not isinstance(score_vs_par, int):
        raise TypeError(
            f"Tuloksen pitää olla kokonaisluku, "
            f"sait: {type(score_vs_par)}"
        )

    # Ääritapaukset jotka eivät mahdu taulukkoon
    if score_vs_par <= -4:
        return "Condor"
    if score_vs_par >= 4:
        return "Very High Score"

    # Hakutaulukko: numero -> golftermi
    classifications = {
        -3: "Albatross",
        -2: "Eagle",
        -1: "Birdie",
        0: "Par",
        1: "Bogey",
        2: "Double Bogey",
        3: "Triple Bogey",
    }
    return classifications[score_vs_par]


def calculate_total_score(scorecard: dict, pars: dict) -> dict:
    """Laske kokonaistulos kaikille pelatuille reijille.

    Args:
        scorecard: Tuloskortti-sanakirja ``{reikä: lyönnit}``.
        pars: Par-arvo-sanakirja ``{reikä: par}``. Jokaisella
            tuloskortin reiällä täytyy olla vastaava par-arvo.

    Returns:
        Sanakirja, joka sisältää seuraavat avaimet:

        - ``"total_strokes"`` (int): Lyöntien kokonaismäärä.
        - ``"total_par"`` (int): Parin kokonaismäärä.
        - ``"total_vs_par"`` (int): Kokonaistulos suhteessa pariin.
        - ``"holes"`` (dict): Reikäkohtaiset tulokset sanakirjana,
          jossa jokainen arvo sisältää avaimet ``"strokes"``,
          ``"par"``, ``"vs_par"`` ja ``"classification"``.

    Raises:
        ValueError: Jos scorecard tai pars on tyhjä.
        ValueError: Jos jollekin tuloskortin reiälle puuttuu par-arvo.
    """
    # Tarkistetaan että tuloskortti ei ole tyhjä
    if not scorecard:
        raise ValueError("Tuloskortti ei voi olla tyhjä")
    if not pars:
        raise ValueError("Par-arvot eivät voi olla tyhjiä")

    # Tarkistetaan että jokaisella reiällä on par-arvo
    missing = [h for h in scorecard if h not in pars]
    if missing:
        raise ValueError(
            f"Par-arvot puuttuvat reijiltä: {missing}"
        )

    # Lasketaan summat
    total_strokes = sum(scorecard.values())
    total_par = sum(pars[h] for h in scorecard)
    total_vs_par = total_strokes - total_par

    # Käydään läpi jokainen reikä ja luokitellaan tulos
    hole_results = {}
    for hole, strokes in scorecard.items():
        vs_par = calculate_score_vs_par(strokes, pars[hole])
        hole_results[hole] = {
            "strokes": strokes,
            "par": pars[hole],
            "vs_par": vs_par,
            "classification": classify_hole_score(vs_par),
        }

    return {
        "total_strokes": total_strokes,
        "total_par": total_par,
        "total_vs_par": total_vs_par,
        "holes": hole_results,
    }


def generate_scorecard(
    player_name: str,
    scorecard: dict,
    pars: dict,
    handicap_index: float = None,
    slope: int = None,
    course_rating: float = None,
) -> str:
    """Luo tulostettavan tuloskortin pelaajalle.

    Jos ``handicap_index``, ``slope`` ja ``course_rating`` kaikki
    annetaan, lasketaan myös tasoitettu tulos (netto).

    Args:
        player_name: Pelaajan nimi (ei voi olla tyhjä tai pelkkää
            välilyöntiä).
        scorecard: Tuloskortti-sanakirja ``{reikä: lyönnit}``.
        pars: Par-arvo-sanakirja ``{reikä: par}``.
        handicap_index: Pelaajan handicap-indeksi (valinnainen).
            Jos annettu, täytyy myös antaa slope ja course_rating.
        slope: Kentän slope-arvo (valinnainen).
        course_rating: Kentän course rating (valinnainen).

    Returns:
        Monirivinen merkkijono, joka sisältää reikäkohtaiset tulokset,
        yhteenvedon ja mahdollisen nettotuloksen.

    Raises:
        ValueError: Jos player_name on tyhjä tai pelkkää välilyöntiä.
        ValueError: Jos scorecard tai pars on virheellinen
            (delegoidaan calculate_total_score-funktiolle).
        ValueError: Jos tasoitusparametrit ovat sallitun välin
            ulkopuolella (delegoidaan calculate_playing_handicap-
            funktiolle).
    """
    # Tarkistetaan pelaajan nimi
    if not isinstance(player_name, str) or not player_name.strip():
        raise ValueError("Pelaajan nimi ei voi olla tyhjä")

    # Lasketaan perustulokset
    results = calculate_total_score(scorecard, pars)

    # Aloitetaan tuloskortin rakentaminen
    lines = [
        f"=== TULOSKORTTI: {player_name.strip()} ===",
        (
            f"{'Reikä':<8} {'Par':<6} "
            f"{'Lyönnit':<10} {'Tulos':<10} {'Luokitus'}"
        ),
        "-" * 55,
    ]

    # Lisätään jokainen reikä omalle rivilleen
    for hole in sorted(results["holes"]):
        h = results["holes"][hole]
        # E = even (tasan parissa), muuten näytetään + tai -
        vs_par_str = "E" if h["vs_par"] == 0 else f"{h['vs_par']:+d}"
        lines.append(
            f"{hole:<8} {h['par']:<6} {h['strokes']:<10}"
            f" {vs_par_str:<10} {h['classification']}"
        )

    # Yhteenveto
    lines.append("-" * 55)
    total_vs_par = results["total_vs_par"]
    total_vs_par_str = (
        "E" if total_vs_par == 0 else f"{total_vs_par:+d}"
    )
    lines.append(
        f"{'YHTEENSÄ':<8} {results['total_par']:<6}"
        f" {results['total_strokes']:<10} {total_vs_par_str}"
    )

    # Jos tasoitustiedot on annettu, lasketaan nettotulos
    if all(v is not None for v in [handicap_index, slope, course_rating]):
        playing_hcp = calculate_playing_handicap(
            handicap_index, slope, course_rating, results["total_par"]
        )
        net_score = results["total_strokes"] - playing_hcp
        net_vs_par = net_score - results["total_par"]
        net_vs_par_str = (
            "E" if net_vs_par == 0 else f"{net_vs_par:+d}"
        )
        lines.append("-" * 55)
        lines.append(f"Tasoitus (Playing HCP): {playing_hcp}")
        lines.append(f"Nettotulos: {net_score} ({net_vs_par_str})")

    return "\n".join(lines)
