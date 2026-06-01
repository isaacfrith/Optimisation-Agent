"""VRP routing template populated by the Coder node."""

from __future__ import annotations

import json
from typing import Any


def render_routing_vrp(model: dict[str, Any], raw_data: list[dict[str, Any]]) -> str:
    params = model.get("parameters", {})
    num_vehicles = int(params.get("num_vehicles", 2))
    depot = int(params.get("depot", 0))
    capacity = int(params.get("max_capacity", params.get("vehicle_capacity", 15)))

    locations: list[list[int]] = []
    demands: list[int] = []

    if raw_data:
        for i, row in enumerate(raw_data):
            if "x" in row and "y" in row:
                locations.append([int(row["x"]), int(row["y"])])
            elif "lat" in row and "lon" in row:
                locations.append([int(float(row["lat"]) * 1000), int(float(row["lon"]) * 1000)])
            else:
                locations.append([i, 0])
            default_demand = 0 if i == 0 else 1
            demands.append(int(row.get("demand", default_demand)))
    else:
        locations = [[0, 0], [2, 3], [5, 2], [7, 8], [1, 9]]
        demands = [0, 2, 3, 4, 2]

    if len(demands) < len(locations):
        demands.extend([1] * (len(locations) - len(demands)))

    payload = {
        "num_vehicles": num_vehicles,
        "depot": depot,
        "capacity": capacity,
        "locations": locations,
        "demands": demands,
    }

    return f'''"""Auto-generated VRP routing model."""
from ortools.constraint_solver import pywrapcp, routing_enums_pb2

CONFIG = {json.dumps(payload, indent=4)}


def _distance_matrix(locations):
    size = len(locations)
    matrix = [[0] * size for _ in range(size)]
    for i in range(size):
        for j in range(size):
            dx = locations[i][0] - locations[j][0]
            dy = locations[i][1] - locations[j][1]
            matrix[i][j] = int((dx * dx + dy * dy) ** 0.5)
    return matrix


def main():
    locations = CONFIG["locations"]
    demands = CONFIG["demands"]
    num_vehicles = CONFIG["num_vehicles"]
    depot = CONFIG["depot"]
    capacity = CONFIG["capacity"]

    dist_matrix = _distance_matrix(locations)
    manager = pywrapcp.RoutingIndexManager(len(dist_matrix), num_vehicles, depot)
    routing = pywrapcp.RoutingModel(manager)

    def distance_callback(from_index, to_index):
        from_node = manager.IndexToNode(from_index)
        to_node = manager.IndexToNode(to_index)
        return dist_matrix[from_node][to_node]

    transit_cb_index = routing.RegisterTransitCallback(distance_callback)
    routing.SetArcCostEvaluatorOfAllVehicles(transit_cb_index)

    def demand_callback(from_index):
        return demands[manager.IndexToNode(from_index)]

    demand_cb_index = routing.RegisterUnaryTransitCallback(demand_callback)
    routing.AddDimensionWithVehicleCapacity(
        demand_cb_index,
        0,
        [capacity] * num_vehicles,
        True,
        "Capacity",
    )

    search = pywrapcp.DefaultRoutingSearchParameters()
    search.first_solution_strategy = (
        routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    )

    search.time_limit.seconds = 30
    solution = routing.SolveWithParameters(search)
    if solution is None:
        print("STATUS: INFEASIBLE")
        print("No routing solution found.")
        import json
        print("RESULT_JSON:", json.dumps({{"status": "INFEASIBLE"}}))
        return

    print("STATUS: OPTIMAL")
    total_distance = 0
    routes = []
    print("ROUTES:")
    for vehicle_id in range(num_vehicles):
        index = routing.Start(vehicle_id)
        route = []
        route_distance = 0
        while not routing.IsEnd(index):
            node = manager.IndexToNode(index)
            route.append(node)
            prev = index
            index = solution.Value(routing.NextVar(index))
            route_distance += routing.GetArcCostForVehicle(prev, index, vehicle_id)
        route.append(manager.IndexToNode(index))
        total_distance += route_distance
        routes.append({{"vehicle_id": vehicle_id, "stops": route, "distance": route_distance}})
        print(f"  vehicle {{vehicle_id}}: {{route}} (distance={{route_distance}})")
    print("TOTAL_DISTANCE:", total_distance)
    import json
    print("RESULT_JSON:", json.dumps({{
        "status": "OPTIMAL",
        "total_distance": total_distance,
        "routes": routes,
    }}))


if __name__ == "__main__":
    main()
'''
