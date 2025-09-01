from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime
from enum import Enum
import math

# Enums pour phases et types de finales
class RacePhase(Enum):
    HEAT = "Heat"
    REPECHAGE = "Repechage"
    QUARTER_FINAL = "Quarterfinal"
    SEMI_FINAL = "Semifinal"
    FINAL = "Final"

class FinalType(Enum):
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    E = "E"

# Définition des classes
@dataclass
class BoatClass:
    code: str
    name: str
    num_rowers: int
    gender: str
    includes_coxswain: bool = False

@dataclass
class Athlete:
    id: int
    name: str
    gender: str
    date_of_birth: datetime
    nationality: str
    categories: List[str]
    active_status: str = "active"
    race_points_by_boat: Dict[str, float] = field(default_factory=dict)
    race_history: List['RaceResult'] = field(default_factory=list)



@dataclass
class Crew:
    id: str
    athletes: List[Athlete]
    boat_class: BoatClass
    country: str
    events_participated: List['RaceResult'] = field(default_factory=list)
    crew_history: List[Dict] = field(default_factory=list)
    last_composition_date: Optional[datetime] = None
    stability_score: float = 0.0

@dataclass
class RaceResult:
    id: str
    race_event: 'RaceEvent'
    race_phase: RacePhase
    final_type: Optional[FinalType] = None
    race_date: Optional[datetime] = None
    weather_conditions: Dict[str, float] = field(default_factory=dict)
    participations: List[Dict] = field(default_factory=list)
    # participations : liste de dicts avec
    # { "crew": Crew, "rank": int, "time_seconds": float }

@dataclass
class RaceEvent:
    id: str
    type_event: str
    event_level: str
    weight_factor: float
    boat_class: BoatClass
    races: List[RaceResult] = field(default_factory=list)
    world_record_seconds: Optional[float] = None

    @property
    def participations(self) -> List[int]:
        ids = set()
        for r in self.races:
            for p in r.participations:
                ids.add(p["crew"].id)
        return list(ids)
    @property
    def participations_crew_dict(self) -> Dict[int, Crew]:
        crew_dict = {}
        for r in self.races:
            for p in r.participations:
                crew = p["crew"]
                if crew.id not in crew_dict:
                    crew_dict[crew.id] = crew
        return crew_dict



    @property
    def start_date(self) -> Optional[datetime]:
        dates = [r.race_date for r in self.races if r.race_date]
        return min(dates) if dates else None

    @property
    def end_date(self) -> Optional[datetime]:
        dates = [r.race_date for r in self.races if r.race_date]
        return max(dates) if dates else None

    # Nouvelle version : ne retourner que les rangs globaux associés aux crews

    @property
    def final_classification(self) -> Dict[int, int]:
        final_order = {ftype: idx for idx, ftype in enumerate(FinalType)}
        all_participations = []
        for r in self.races:
            if r.race_phase == RacePhase.FINAL and r.final_type is not None:
                for p in r.participations:
                    all_participations.append({
                        "crew": p["crew"],
                        "rank": p["rank"],
                        "final_type": r.final_type
                    })

        sorted_participations = sorted(
            all_participations,
            key=lambda x: (final_order.get(x["final_type"], 999), x["rank"])
        )

        result = {}
        for i, p in enumerate(sorted_participations, start=1):
            result[p["crew"].id] = i  # clé = crew_id, valeur = rang global

        return result

    @property
    def best_times_by_crew(self) -> Dict[int, float]:
        bests = {}
        for race in self.races:
            if race.race_phase != RacePhase.HEAT:
                for p in race.participations:
                    crew_id = p["crew"].id
                    time = p["time_seconds"]
                    if crew_id not in bests or time < bests[crew_id]:
                        bests[crew_id] = time
        return bests

    @property
    def best_time_event(self) -> Dict[int, float]:
        best = {}
        for race in self.races:
            if race.race_phase != RacePhase.HEAT:
                for p in race.participations:
                    crew_id = p["crew"].id
                    time = p["time_seconds"]
                    if len(best)== 0:
                        best[crew_id]=time
                    elif time < min(best.values()):
                        best[crew_id] = time
        return best

    @property
    def strength_of_field(self) -> float:
        total = 0.0
        for race in self.races:
            if race.race_phase == RacePhase.HEAT:
                for p in race.participations:
                    crew = p["crew"]
                    crew_points = sum(
                        sum(ath.race_points_by_boat.values()) for ath in crew.athletes
                    )
                    total += crew_points
        return total

    # Mise à jour de la classe RankingSystem pour inclure all_crews et all_athletes en plus des événements filtrés

@dataclass
class RankingSystem:
    boat_class: BoatClass
    race_events: List[RaceEvent] = field(default_factory=list)
    all_crews: List[Crew] = field(default_factory=list)
    all_athletes : List[Athlete]= field(default_factory=list)

    def all_crews_calculation(self):
        for race in self.race_events:
            crews_dict = race.participations_crew_dict
            for crew in crews_dict.values() :
                if crew not in self.all_crews :
                    self.all_crews.append(crew)

    def all_athletes_calculations(self):
        for crew in self.all_crews :
            for athlete in crew.athletes :
                if athlete not in self.all_athletes :
                    self.all_athletes.append(athlete)




    def coefficient_A(self, rank: int) -> float:
        if rank == 1:
            return 1.0
        elif rank == 2:
            return 0.9
        elif rank == 3:
            return 0.8
        else:
            return max(0.0, 0.75 - 0.05 * (rank - 4))

    def coefficient_B(self, event: RaceEvent) -> float:
        """
        Calcule le coefficient B pour un événement donné.
        B = force_du_plateau / somme_des_points_des_n_meilleurs_équipages_sur_le_ranking
        où n = nombre d'équipages engagés en HEATS
        """
        # Récupération des crews engagés dans les heats de ce type de bateau
        crews_in_heats = []
        for race in event.races:
            if race.race_phase == RacePhase.HEAT:
                for p in race.participations:
                    crew = p["crew"]
                    if crew.boat_class.code == self.boat_class.code:
                        crews_in_heats.append(crew)

        n = len(crews_in_heats)
        if n == 0:
            return 0.0

        # Tous les crews de ce ranking system (classés par total de points sur ce type de bateau)
        crew_ranking_points = []
        for crew in self.all_crews:
            total = sum(
                ath.race_points_by_boat.get(self.boat_class.code, 0.0) for ath in crew.athletes
            )
            crew_ranking_points.append(total)

        # Tri décroissant des points sur le ranking
        top_n_sum = sum(sorted(crew_ranking_points, reverse=True)[:n])

        # Force du plateau = somme des points des crews en HEATS dans l'événement
        force = 0.0
        for crew in crews_in_heats:
            force += sum(
                ath.race_points_by_boat.get(self.boat_class.code, 0.0) for ath in crew.athletes
            )

        return force / top_n_sum if top_n_sum > 0 else 0.0

    def coefficient_C(self, event:RaceEvent , best_time_crew: float) -> float:
        best_time_event = min(event.best_time_event.values())
        world_record_time = event.world_record_seconds
        Coeff1 = best_time_crew / world_record_time
        Coeff2 = best_time_crew / best_time_event

        return (Coeff1 + Coeff2) / 2


    def compute_points_for_participation(self, event: RaceEvent , id_crew : int) -> float:

        if event.boat_class.code == self.boat_class.code:
            final_ranking_crew = event.final_classification[id_crew]
            best_time_crew = event.best_times_by_crew[id_crew]

            A = self.coefficient_A(final_ranking_crew)
            B = self.coefficient_B(event)
            RP = event.weight_factor
            C = self.coefficient_C(event, best_time_crew)

            score = 0.5 * A + 0.3 * B + 0.2 * C

            return score * RP * 1000
        else :
            return 0.0

    def update_rankings(self):
        for event in self.race_events:
            if event.boat_class.code != self.boat_class.code:
                continue


            for id_crew in event.participations:
                crew = event.participations_crew_dict[id_crew]
                points = self.compute_points_for_participation(event, id_crew)

                if points > 0:
                    for athlete in crew.athletes:
                        current = athlete.race_points_by_boat.get(self.boat_class.code, 0.0)
                        athlete.race_points_by_boat[self.boat_class.code] = current + points / len(crew.athletes)
                        # ajouter athlete.history
                else :
                    print("error: points <= 0 for crew id ", id_crew, " in event ", event.id, " with boat class ", self.boat_class.code, " and points ", points)

    def get_athlete_ranking(self) -> List[Dict]:
        """
        Retourne une liste classée des athlètes selon leurs points pour la boat_class considérée.
        """
        ranking = []
        for athlete in self.all_athletes:
            points = athlete.race_points_by_boat.get(self.boat_class.code, 0.0)
            ranking.append({"athlete_id": athlete.id, "name": athlete.name, "points": points})

        return sorted(ranking, key=lambda x: x["points"], reverse=True)

    def get_crew_ranking(self) -> List[Dict]:
        """
        Retourne une liste classée des crews (bateaux) selon la somme des points des rameurs.
        """
        ranking = []
        for crew in self.all_crews:
            total_points = sum(
                athlete.race_points_by_boat.get(self.boat_class.code, 0.0) for athlete in crew.athletes
            )
            ranking.append({
                "crew_id": crew.id,
                "country": crew.country,
                "boat_class": crew.boat_class.code,
                "points": total_points
            })

        return sorted(ranking, key=lambda x: x["points"], reverse=True)


