import io
import zipfile
import requests
import pandas as pd
from geopy.distance import geodesic



# Download and read GTFS dataset

URL = "https://urbandata.sofia.bg/dataset/gtfs-static/resource/14d80624-1144-40a7-8009-0e9e971ce7ec/download/gtfs.zip"


response = requests.get(URL)
zip_file = zipfile.ZipFile(io.BytesIO(response.content))

routes = pd.read_csv(zip_file.open("routes.txt"))
trips = pd.read_csv(zip_file.open("trips.txt"))
shapes = pd.read_csv(zip_file.open("shapes.txt"))
stops = pd.read_csv(zip_file.open("stops.txt"))


# Prepare dataframes

filter_trips = trips[['trip_id','route_id', 'shape_id', 'trip_headsign' ]]
filter_trips = filter_trips.drop_duplicates(subset=['route_id','trip_headsign','shape_id'])
filter_trips = filter_trips.sort_values(by=['trip_id'])

filtered_routes = routes[['route_id', 'route_short_name']]

filtered_stops = stops[['stop_lat', 'stop_lon','stop_name']]



def calculate_distance(row1, row2, lat_col, lon_col):
    """
    Calculate geodesic distance (meters) between coordinates
    stored in two DataFrame rows.
    """
    coords_1 = (row1[lat_col], row1[lon_col])
    coords_2 = (row2[lat_col], row2[lon_col])

    return geodesic(coords_1, coords_2).meters


def add_distances(df, lat_col, lon_col):

    """
    Adds distance_between_points and shape_dist_traveled to df.
    Requires a calculate_distance(row1, row2) function.
    """
    
    distances = [0]
    for i in range(1, len(df)):
        dist = calculate_distance(df.iloc[i - 1], df.iloc[i], lat_col, lon_col)
        distances.append(dist)
    
    # Creating the needed columns

    df = df.copy()
    df['distance_between_points'] = distances
    df['shape_dist_traveled'] = df['distance_between_points'].cumsum()
    df['distance_between_points'] =  df['distance_between_points'].round(2)
    df['shape_dist_traveled'] = df['shape_dist_traveled'].round(2)
    
    return df



# Merge GTFS tables


trips_shapes_df = pd.merge(filter_trips,shapes, on='shape_id')

trips_shapes_route_df = pd.merge(trips_shapes_df, filtered_routes, on='route_id')

final_df = pd.merge(trips_shapes_route_df, filtered_stops, 
                 left_on=['shape_pt_lat', 'shape_pt_lon'],
                 right_on=['stop_lat', 'stop_lon'], 
                 how='left'
                )


final_df = add_distances(final_df, 'shape_pt_lat', 'shape_pt_lon')

final_df = final_df[[ 'route_short_name', 'trip_headsign', 'stop_name','shape_pt_sequence',
                      'shape_dist_traveled','distance_between_points']]



print(final_df)

