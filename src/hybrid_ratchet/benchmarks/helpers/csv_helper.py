import csv


def write_results(rows, file_name):
    '''Writes results from benchmarks to a csv file.'''
    with open(file_name, "w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0].keys()),
        )
        writer.writeheader()
        writer.writerows(rows)