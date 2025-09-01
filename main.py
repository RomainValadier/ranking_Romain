# This is a sample Python script.

# Press Maj+F10 to execute it or replace it with your code.
# Press Double Shift to search everywhere for classes, files, tool windows, actions, and settings.

from ranking import Athlete , BoatClass, Crew, RaceResult, RaceEvent, RacePhase, FinalType , RankingSystem
from datetime import datetime, timedelta
from enum import Enum
from random import randint, uniform



# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    # Génération des données
    boat_class_2x = BoatClass(code="2x", name="Double Scull", num_rowers=2 , gender='Male', includes_coxswain=False)


    # Athlètes
    athletes = []
    for i in range(12):
        athletes.append(Athlete(
            id=i,
            name=f"Athlete_{i}",
            gender="M",
            date_of_birth=datetime(2000 - i % 5, 1, 1),
            nationality=f"NAT{i % 3}",
            categories=["Senior"],
            race_points_by_boat={"2x": 0}
        ))

    # Crews
    crews = []
    for i in range(6):
        crews.append(Crew(
            id=i,
            athletes=[athletes[2 * i], athletes[2 * i + 1]],
            boat_class=boat_class_2x,
            country=f"Country_{i}"
        ))



    def generate_participation_block(crews, base_time):
        # Génère des temps aléatoires autour de base_time
        participations = [{
            "crew": crew,
            "time_seconds": round(base_time + uniform(-5, 5), 2)
        } for crew in crews]

        # Trie les participations par temps croissant (meilleur temps = rang 1)
        participations.sort(key=lambda p: p["time_seconds"])

        # Attribue les rangs en fonction de l'ordre des temps
        for idx, p in enumerate(participations, start=1):
            p["rank"] = idx

        return participations


    base_date = datetime(2025, 7, 1)
    heat1 = RaceResult(id=1, race_event=None, race_phase=RacePhase.HEAT, race_date=base_date,
                       participations=generate_participation_block(crews[:3], 380))
    heat2 = RaceResult(id=2, race_event=None, race_phase=RacePhase.HEAT, race_date=base_date,
                       participations=generate_participation_block(crews[3:], 382))
    finale_a = RaceResult(id=3, race_event=None, race_phase=RacePhase.FINAL, final_type=FinalType.A,
                          race_date=base_date + timedelta(days=1),
                          participations=generate_participation_block(crews, 378))

    # Création de l'événement
    event_WC = RaceEvent(id=1, type_event="World Cup", event_level="International", weight_factor=1.0,
                      boat_class=boat_class_2x, races=[heat1, heat2, finale_a], world_record_seconds=372.0)

    # Assigner event à chaque course
    for race in event_WC.races:
        race.race_event = event_WC

    # Affichage brut des courses simulées
    results_data = []
    for race in event_WC.races:
        for p in race.participations:
            results_data.append({
                "Phase": race.race_phase.value,
                "Finale": race.final_type.name if race.final_type else "-",
                "Date": race.race_date.date(),
                "Crew ID": p["crew"].id,
                "Pays": p["crew"].country,
                "Temps (s)": p["time_seconds"],
                "Rang": p["rank"]
            })

    # Affichage des résultats
    print("Résultats des courses simulées :")
    for result in results_data:
        print(f"{result['Phase']} | {result['Finale']} | {result['Date']} | "
              f"Crew ID: {result['Crew ID']} | Pays: {result['Pays']} | "
              f"Temps: {result['Temps (s)']} s | Rang: {result['Rang']}")

    ranking_2x = RankingSystem(boat_class=boat_class_2x, race_events=[event_WC])
    ranking_2x.all_crews_calculation()
    ranking_2x.all_athletes_calculations()
    ranking_2x.update_rankings()

    athlete_ranking = ranking_2x.get_athlete_ranking()
    crew_ranking = ranking_2x.get_crew_ranking()

    for i, rower in enumerate(athlete_ranking, start=1):
        print(f"{i}. {rower['name']} - {rower['points']:.2f} points")


    for i, crew in enumerate(crew_ranking, start=1):
        print(f"{i}. Crew {crew['crew_id']} ({crew['country']}) - {crew['points']:.2f} points")


