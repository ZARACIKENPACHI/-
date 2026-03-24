import pandas as pd
import ast
import numpy as np

def main():
    # Load the CSV files
    linked_list_path = 'linked_list.csv'
    final_clusters_path = 'final_clusters.csv'

    linked_list_df = pd.read_csv(linked_list_path)
    final_clusters_df = pd.read_csv(final_clusters_path)

    # Function to parse the bounds from the string
    def parse_bounds(bounds_str):
        return ast.literal_eval(bounds_str)

    # Parse the bounds and convert them to a more usable format
    final_clusters_df['low,high(X)'] = final_clusters_df['low,high(X)'].apply(parse_bounds)
    final_clusters_df['low,high(Y)'] = final_clusters_df['low,high(Y)'].apply(parse_bounds)

    # Convert bounds to numpy arrays for faster computation
    final_clusters_df['low(X)'] = final_clusters_df['low,high(X)'].apply(lambda x: x[0])
    final_clusters_df['high(X)'] = final_clusters_df['low,high(X)'].apply(lambda x: x[1])
    final_clusters_df['low(Y)'] = final_clusters_df['low,high(Y)'].apply(lambda x: x[0])
    final_clusters_df['high(Y)'] = final_clusters_df['low,high(Y)'].apply(lambda x: x[1])

    # Initialize a results list
    results = []

    # Iterate over the linked list DataFrame
    for i, linked_row in linked_list_df.iterrows():
        node = linked_row['Node']
        dimension = linked_row['Dimension']
        contents = ast.literal_eval(linked_row['Contents'])
        
        # Filter the final_clusters DataFrame for the matching Node and Dimension
        matching_clusters = final_clusters_df[
            (final_clusters_df['Node'] == node) & 
            (final_clusters_df['Dimension'] == dimension)
        ]
        
        if matching_clusters.empty:
            continue
        
        # Convert contents to numpy array for faster computation
        contents_array = np.array(contents)
        
        # Check each matching cluster's bounds using vectorized operations
        for j, cluster_row in matching_clusters.iterrows():
            x_within_bounds = (contents_array >= cluster_row['low(X)']) & (contents_array <= cluster_row['high(X)'])
            y_within_bounds = (contents_array >= cluster_row['low(Y)']) & (contents_array <= cluster_row['high(Y)'])
            
            for k, number in enumerate(contents):
                results.append({
                    'Node': node,
                    'Dimension': dimension,
                    'Number': number,
                    'X_within_bounds': x_within_bounds[k],
                    'Y_within_bounds': y_within_bounds[k]
                })

    # Convert the results to a DataFrame
    results_df = pd.DataFrame(results)

    # Save the results to a new CSV file
    output_path = 'checked_contents_results.csv'
    results_df.to_csv(output_path, index=False)

    #Do a Or operation on the X_within_bounds and Y_within_bounds columns
    results_df['Within_Bounds'] = results_df['X_within_bounds'] | results_df['Y_within_bounds']

    #update the checked_contents_results.csv file 
    results_df.to_csv(output_path, index=False)

    #count the number of rows that are within bounds 
    within_bounds_count = results_df['Within_Bounds'].sum()
    print(f'Data within bounds: {within_bounds_count}')

    #count the number of rows that are not within bounds
    not_within_bounds_count = results_df.shape[0] - within_bounds_count
    print(f'Data not within bounds: {not_within_bounds_count}')

    # check the success rate of the filtering
    total_count = results_df.shape[0]
    within_bounds_count = results_df['Within_Bounds'].sum()
    success_rate = within_bounds_count / total_count * 100

    print(f'Success rate: {success_rate:.2f}%')

if __name__ == "__main__":
    main()