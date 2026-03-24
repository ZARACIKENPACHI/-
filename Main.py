import os
import numpy as np
import pandas as pd
import random
import matplotlib.pyplot as plt
from sklearn.cluster import DBSCAN, OPTICS, AgglomerativeClustering
import Conbine_clusters
import csv
import filter

class Node:
    def __init__(self, data):
        self.data = data
        self.next = None

class LinkedList:
    def __init__(self):
        self.head = None
        self.tail = None

    def addNode(self, data):
        newNode = Node(data)
        if self.head is None:
            self.head = newNode
            self.tail = newNode
        else:
            self.tail.next = newNode
            self.tail = newNode

    def append_to_node(self, index, data):
        current = self.head
        for _ in range(index):
            if current.next is not None:
                current = current.next
        current.data.append(data)
        return

    def count_numbers_in_nodes(self):
        current = self.head
        while current is not None:
            total_numbers = 0
            for array in current.data:
                if isinstance(array, (np.ndarray, list)):
                    total_numbers += self.count_numbers_recursive(array)
                else:
                    total_numbers += 1
            array_count = len(current.data)
            print(f"Node {node_index} has {array_count} arrays with a total of {total_numbers} numbers.")
            node_index += 1
            current = current.next

    def count_numbers_recursive(self, array):
        total_numbers = 0
        for elem in array:
            if isinstance(elem, (np.ndarray, list)):
                total_numbers += self.count_numbers_recursive(elem)
            else:
                total_numbers += 1
        return total_numbers

    def get_pairs(self):
        pairs_list = []
        current = self.head
        while current is not None:
            for array in current.data:
                pairs_list.extend(array)
            current = current.next
        return pairs_list

    def aggregate_data(self):
        aggregated_data = []
        current = self.head
        while current is not None:
            node_aggregates = []
            for array in current.data:
                array = np.array(array)  # Ensure the data is in NumPy array format
                node_aggregates.append({
                    'mean': np.mean(array),
                    'sum': np.sum(array),
                    'min': np.min(array),
                    'max': np.max(array),
                    'std': np.std(array)
                })
            aggregated_data.append(node_aggregates)
            current = current.next
        return aggregated_data
    
    def save_to_csv(self, filename):
        with open(filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['Node', 'Dimension', 'Contents'])
            current = self.head
            node_index = 1
            while current is not None:
                for dim_index, content in enumerate(current.data, start=1):
                    writer.writerow([node_index, dim_index, content])
                current = current.next
                node_index += 1


N = 10

# Create a linked list of n nodes with empty lists
linked_list = LinkedList()
for i in range(N):
    linked_list.addNode([])

# Create a linked list of n nodes with empty lists for pairs
pairs = LinkedList()
for i in range(N):
    pairs.addNode([])

# Generate numbers using Gaussian distribution
def trunc_gauss(mu, sigma, bottom, top):
    a = random.gauss(mu, sigma)
    while not (bottom <= a <= top):
        a = random.gauss(mu, sigma)
    return a

# Generate a pair of random numbers with a range of bottom to top where the first number is less than the second
def pair(bottom, top):
    a = random.uniform(bottom, top)
    b = random.uniform(bottom, top)
    while not (a < b):
        a = random.uniform(bottom, top)
        b = random.uniform(bottom, top)
    return [a, b]

# Generate a pair of Gaussian distributed numbers within the specified range
def gauss_pair(mu, sigma, bottom, top):
    a = trunc_gauss(mu, sigma, bottom, top)
    b = trunc_gauss(mu, sigma, bottom, top)
    while not (a < b):
        a = trunc_gauss(mu, sigma, bottom, top)
        b = trunc_gauss(mu, sigma, bottom, top)
    return [a, b]

# Read the CSV file containing data
df = pd.read_csv('PRSA_Data_Nongzhanguan_20130301-20170228.csv')

# Export statistical summaries (mean, std, min, max) of numerical data to CSV
df.iloc[:, 5:].describe().to_csv('summary.csv')
df_stats = pd.read_csv('summary.csv')

Number_of_repeats = 500  # Number of times to repeat generating random numbers for each node

# Iterate through all nodes and append data for each statistical feature
for node_index in range(N):
    for column in df_stats.columns[1:]:  # Iterate over columns containing statistical data
        arr = []
        arr_pairs = []
        mu = df_stats[column].mean()
        sigma = df_stats[column].std()
        bottom = df_stats[column].min()
        top = df_stats[column].max()
        for _ in range(Number_of_repeats):
            arr.append(trunc_gauss(mu, sigma, bottom, top))
            arr_pairs.append(gauss_pair(mu, sigma, bottom, top))
        linked_list.append_to_node(node_index, arr)
        pairs.append_to_node(node_index, arr_pairs)

# Create a directory to save diagrams if it doesn't exist
diagrams_dir = 'Diagrams'
if not os.path.exists(diagrams_dir):
    os.makedirs(diagrams_dir)

# Function to get cluster points as a list
def get_cluster_points(cluster_points):
    return cluster_points.tolist()

# Function to get cluster bounding box and distance
def get_cluster_bounding_box_and_distance(cluster_points):
    min_values = np.min(cluster_points, axis=0)
    max_values = np.max(cluster_points, axis=0)
    distance = np.linalg.norm(max_values - min_values)
    return min_values, max_values, distance

# Process each node in the linked list of pairs
current_node = pairs.head
node_index = 0
cluster_bounds = []  # List to store cluster bounds for each node and dimension
cluster_points_file = 'cluster_points.txt'  # File to save cluster points

# Iterate through each node in the linked list
with open(cluster_points_file, 'w') as cp_file:
    while current_node is not None:
        node_cluster_bounds = []  # List for cluster bounds for the current node
        for dim_index, dimension in enumerate(current_node.data):
            dimension_array = np.array(dimension)  # Convert dimensions to numpy array
            
            # DBSCAN clustering
            dbscan = DBSCAN(eps=500, min_samples=5)
            dbscan.fit(dimension_array)
            cluster_labels = dbscan.labels_
            
            # Calculate cluster bounds and save points
            for cluster_label in np.unique(cluster_labels):
                if cluster_label != -1:  # If not noise
                    cluster_points = dimension_array[cluster_labels == cluster_label]
                    min_values, max_values, distance = get_cluster_bounding_box_and_distance(cluster_points)
                    node_cluster_bounds.append((dim_index, node_index, 'DBSCAN', cluster_label, min_values, max_values, distance))
                    
                    # Write cluster points to the file
                    cp_file.write(f"Node {node_index + 1}, Dimension {dim_index + 1}, Cluster {cluster_label + 1} Points DB SCAN:\n")
                    points_list = get_cluster_points(cluster_points)
                    for point in points_list:
                        cp_file.write(f"{point}\n")
                    cp_file.write("\n")
                    
            # # Visualize clusters
            # plt.figure(figsize=(10, 8))
            # plt.scatter(dimension_array[:, 0], dimension_array[:, 1], c=cluster_labels, cmap='viridis', alpha=0.5)
            # plt.title(f'Clusters in Dimension {dim_index+1} of Node {node_index+1}(DBScan)')
            # plt.xlabel('X')
            # plt.ylabel('Y')
            # plt.grid(True)
            # plt.colorbar(label='Cluster Label')
            # plt.savefig(os.path.join(diagrams_dir, f'node_{node_index}_dimension_{dim_index}_clusters_DBScan.png'))
            plt.close()  # Close the plot to prevent display

            # print(f"\nNode {node_index+1}, Dimension {dim_index+1}:(DBScan) Number of clusters : {len(np.unique(cluster_labels)) - 1}")

            # Agglomerative clustering with density threshold filtering
            min_cluster_samples = 10  # Minimum number of samples per cluster (adjust as needed)

            # Agglomerative clustering (Exclude clusters with fewer than min_cluster_samples)
            agglomerative = AgglomerativeClustering(n_clusters=None, distance_threshold=3000, compute_full_tree=True)
            agglomerative.fit(dimension_array)
            cluster_labels_agglomerative = agglomerative.labels_

            # Filter out clusters based on minimum density threshold
            unique_labels, counts = np.unique(cluster_labels_agglomerative, return_counts=True)
            valid_clusters = unique_labels[counts >= min_cluster_samples]

            # Iterate over valid clusters
            for cluster_label in valid_clusters:
                if cluster_label != -1:  # If not noise and meets density threshold
                    cluster_points = dimension_array[cluster_labels_agglomerative == cluster_label]
                    min_values, max_values, distance = get_cluster_bounding_box_and_distance(cluster_points)

                    # Write cluster points to the file
                    cp_file.write(f"Node {node_index + 1}, Dimension {dim_index + 1}, Cluster {cluster_label + 1} Points Agglomerative:\n")
                    points_list = get_cluster_points(cluster_points)
                    for point in points_list:
                        cp_file.write(f"{point}\n")
                    cp_file.write("\n")

                    node_cluster_bounds.append((dim_index, node_index, 'Agglomerative', cluster_label, min_values, max_values, distance))

            colors = plt.cm.viridis(np.linspace(0, 1, len(valid_clusters)))
            
            # # Iterate over all clusters including noise (-1)
            # plt.figure(figsize=(10, 8))
            # for cluster_label in np.unique(cluster_labels_agglomerative):
            #     cluster_mask = (cluster_labels_agglomerative == cluster_label)
            #     if cluster_label == -1:
            #         plt.scatter(dimension_array[cluster_mask, 0], dimension_array[cluster_mask, 1],
            #                     color='gray', alpha=0.5, label='Noise')
            #     elif cluster_label in valid_clusters:
            #         color_index = np.where(valid_clusters == cluster_label)[0][0]
            #         plt.scatter(dimension_array[cluster_mask, 0], dimension_array[cluster_mask, 1],
            #                     color=colors[color_index], alpha=0.5, label=f'Cluster {cluster_label + 1}')
            #     else:
            #         # Plot invalid clusters (not meeting density threshold) in gray
            #         plt.scatter(dimension_array[cluster_mask, 0], dimension_array[cluster_mask, 1],
            #                     color='gray', alpha=0.5)

            # plt.title(f'Clusters in Dimension {dim_index+1} of Node {node_index+1} (Agglomerative)')
            # plt.xlabel('X')
            # plt.ylabel('Y')
            # plt.grid(True)
            # plt.colorbar(label='Cluster Label')
            # plt.legend()
            # plt.savefig(os.path.join(diagrams_dir, f'node_{node_index}_dimension_{dim_index}_clusters_Agglomerative.png'))
            # plt.close()  # Close plot to prevent display
                        

            # print(f"Node {node_index+1}, Dimension {dim_index+1}: (Agglomerative) Number of clusters: {len(valid_clusters)}")
                    
            # OPTICS clustering
            optics = OPTICS(min_samples=5, max_eps=500)
            cluster_labels_optics = optics.fit_predict(dimension_array)

            # Calculate and save OPTICS cluster bounds
            for cluster_label in np.unique(cluster_labels_optics):
                if cluster_label != -1:  # If not noise
                    cluster_points = dimension_array[cluster_labels_optics == cluster_label]
                    min_values, max_values, distance = get_cluster_bounding_box_and_distance(cluster_points)

                    # Write cluster points to the file
                    cp_file.write(f"Node {node_index + 1}, Dimension {dim_index + 1}, Cluster {cluster_label + 1} Points OPTICS:\n")
                    points_list = get_cluster_points(cluster_points)
                    for point in points_list:
                        cp_file.write(f"{point}\n")
                    cp_file.write("\n")
                
                    # Create the cluster tuple
                    cluster_tuple = (dim_index, node_index, 'OPTICS', cluster_label, min_values, max_values, distance)
                    
                    # Check if the tuple has exactly 7 elements
                    if len(cluster_tuple) == 7:
                        node_cluster_bounds.append(cluster_tuple)
                    else:
                        print(f"Skipping invalid cluster bounds: {cluster_tuple}")

            # # Visualize OPTICS clusters
            # plt.figure(figsize=(10, 8))
            # plt.scatter(dimension_array[:, 0], dimension_array[:, 1], c=cluster_labels_optics, cmap='viridis', alpha=0.5)
            # plt.title(f'Clusters in Dimension {dim_index+1} of Node {node_index+1} (OPTICS)')
            # plt.xlabel('X')
            # plt.ylabel('Y')
            # plt.grid(True)
            # plt.colorbar(label='Cluster Label')
            # plt.savefig(os.path.join(diagrams_dir, f'node_{node_index}_dimension_{dim_index}_clusters_OPTICS.png'))
            # plt.close()  # Close plot to prevent display

            # print(f"Node {node_index+1}, Dimension {dim_index+1} (OPTICS): Number of clusters: {len(np.unique(cluster_labels_optics))}")

        cluster_bounds.append(node_cluster_bounds)  # Append cluster bounds for the current node
        current_node = current_node.next
        node_index += 1

# Save cluster bounds to a csv file
cluster_bounds_file = 'cluster_bounds.csv'
with open(cluster_bounds_file, 'w') as cb_file:
    cb_file.write('Node,Dimension,Method,Cluster,Min Values,Max Values,Distance\n')
    for node_cluster_bounds in cluster_bounds:
        for cluster_tuple in node_cluster_bounds:
            dim_index, node_index, method, cluster_label, min_values, max_values, distance = cluster_tuple
            cb_file.write(f"{node_index + 1},{dim_index + 1},{method},{cluster_label + 1},{min_values},{max_values},{distance}\n")

#run the combine_clusters.py file
Conbine_clusters.main()

# Read the updated combined clusters file
updated_clusters = pd.read_csv('updated_combined_clusters.csv')

#export the the Node,Dimension "low,high(X)","low,high(Y)" columns to a new csv file
output_file_path = 'final_clusters.csv'
updated_clusters[['Node', 'Dimension', 'low,high(X)', 'low,high(Y)']].to_csv(output_file_path, index=False)

# Save the linked list to a CSV file
linked_list.save_to_csv('linked_list.csv')

# Filter the final clusters based on the linked list
filter.main()
