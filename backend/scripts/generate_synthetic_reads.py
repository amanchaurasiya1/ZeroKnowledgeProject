import random

# Function to generate random DNA sequence
def random_dna(length):
    return ''.join(random.choice('ACGT') for _ in range(length))

# Function to get reverse complement
def reverse_complement(seq):
    complement = {'A':'T', 'T':'A', 'C':'G', 'G':'C'}
    return ''.join(complement[base] for base in reversed(seq))

# Parameters
num_reads = 1000    # number of reads
read_length = 100   # length of each read

# File paths (put these in backend/data/ or wherever you want)
r1_file = "../data/synthetic_R1.fastq"
r2_file = "../data/synthetic_R2.fastq"


with open(r1_file, "w") as f1, open(r2_file, "w") as f2:
    for i in range(1, num_reads+1):
        seq1 = random_dna(read_length)
        seq2 = reverse_complement(seq1)  # make R2 the reverse complement of R1

        # Write FASTQ format: @header, sequence, +, quality
        f1.write(f"@read{i}/1\n{seq1}\n+\n{'I'*read_length}\n")
        f2.write(f"@read{i}/2\n{seq2}\n+\n{'I'*read_length}\n")

print(f"Generated {r1_file} and {r2_file} with {num_reads} paired-end reads each.")
