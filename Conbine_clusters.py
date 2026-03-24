import csv
from collections import defaultdict
import pandas as pd

def parse_csv(filename):
    clusters = defaultdict(list)

    with open(filename, newline='') as csvfile:
        reader = csv.DictReader(csvfile)
        for row_num, row in enumerate(reader, start=1):
            try:
                node = int(row.get('Node', '').strip())
                dimension = int(row.get('Dimension', '').strip())
                method = row.get('Method', '').strip()
                cluster_id = int(row.get('Cluster', '').strip())
                min_values = [float(val.strip()) for val in row.get('Min Values', '').strip('[]').split() if val.strip()]
                max_values = [float(val.strip()) for val in row.get('Max Values', '').strip('[]').split() if val.strip()]

                # Validate that min_values and max_values have the same length
                if len(min_values) != len(max_values):
                    raise ValueError("Min Values and Max Values lists have different lengths.")

                distance = float(row.get('Distance', '').strip())
                
                clusters[(node, dimension)].append({
                    'method': method,
                    'cluster_id': cluster_id,
                    'min_values': min_values,
                    'max_values': max_values,
                    'distance': distance
                })
            except (ValueError, KeyError) as e:
                print(f"Error parsing row {row_num}: {e}. Skipping row.")
    
    return clusters

def combine_clusters(clusters):
    combined_clusters = {}

    for key, cluster_list in clusters.items():
        node, dimension = key
        combined_clusters[(node, dimension)] = []

        # Create a dictionary to keep track of merged clusters
        merged_clusters = {}

        # Iterate over each cluster in the current node-dimension combination
        for cluster in cluster_list:
            method = cluster['method']
            cluster_id = cluster['cluster_id']
            min_values = cluster['min_values']
            max_values = cluster['max_values']
            distance = cluster['distance']

            merged = False

            # Check if the current cluster overlaps with any previously merged cluster
            for merged_id, merged_data in merged_clusters.items():
                merged_min_values = merged_data['min_values']
                merged_max_values = merged_data['max_values']

                overlap = True
                for i in range(len(min_values)):
                    if not (min_values[i] <= merged_max_values[i] and max_values[i] >= merged_min_values[i]):
                        overlap = False
                        break

                if overlap:
                    # Merge the clusters
                    merged_data['min_values'] = [min(merged_min_values[i], min_values[i]) for i in range(len(min_values))]
                    merged_data['max_values'] = [max(merged_max_values[i], max_values[i]) for i in range(len(max_values))]
                    merged_data['methods'].add(method)
                    merged = True
                    break

            if not merged:
                # Create a new entry in merged_clusters
                merged_clusters[cluster_id] = {
                    'min_values': min_values,
                    'max_values': max_values,
                    'methods': {method},
                    'distance': distance
                }

        # Add merged clusters to combined_clusters
        for merged_id, merged_data in merged_clusters.items():
            combined_clusters[(node, dimension)].append({
                'cluster_id': merged_id,
                'min_values': merged_data['min_values'],
                'max_values': merged_data['max_values'],
                'methods': list(merged_data['methods']),
                'distance': merged_data['distance']
            })

    return combined_clusters

def combine_values(row):
    min_values = eval(row['Min Values'])
    max_values = eval(row['Max Values'])
    
    low_high_x = (min_values[0], max_values[1])
    low_high_y = (max_values[0], min_values[1])
    
    return pd.Series([low_high_x, low_high_y])

def main():
    filename = 'cluster_bounds.csv'
    clusters = parse_csv(filename)
    combined_clusters = combine_clusters(clusters)

    # Save the combined clusters to a new CSV file
    output_filename = 'combined_clusters.csv'
    with open(output_filename, 'w', newline='') as csvfile:
        fieldnames = ['Node', 'Dimension', 'Cluster ID', 'Methods', 'Min Values', 'Max Values', 'Distance']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

        writer.writeheader()
        for key, value in combined_clusters.items():
            for cluster in value:
                writer.writerow({
                    'Node': key[0],
                    'Dimension': key[1],
                    'Cluster ID': cluster['cluster_id'],
                    'Methods': ', '.join(cluster['methods']),
                    'Min Values': str(cluster['min_values']),
                    'Max Values': str(cluster['max_values']),
                    'Distance': cluster['distance']
                })

    combined_data = []
    for key, value in combined_clusters.items():
        for cluster in value:
            combined_data.append({
                'Node': key[0],
                'Dimension': key[1],
                'Cluster ID': cluster['cluster_id'],
                'Methods': ', '.join(cluster['methods']),
                'Min Values': str(cluster['min_values']),
                'Max Values': str(cluster['max_values']),
                'Distance': cluster['distance']
            })

    df = pd.DataFrame(combined_data)

    # Apply the combine_values function to create low,high(1) and low,high(2)
    df[['low,high(X)', 'low,high(Y)']] = df.apply(combine_values, axis=1)

    # Save the dataframe to a new CSV file
    output_file_path = 'updated_combined_clusters.csv'
    df.to_csv(output_file_path, index=False)

if __name__ == "__main__":
    main()
