import pysam

# Input FASTQ files
r1_file = "../data/synthetic_R1.fastq"
r2_file = "../data/synthetic_R2.fastq"

# Output BAM file
bam_file = "../data/synthetic.bam"

# Create a header for the BAM file
header = {
    'HD': {'VN': '1.0'},
    'SQ': [{'LN': 1000, 'SN': 'chr1'}]  # chromosome length can be arbitrary for synthetic data
}

# Open BAM file for writing
with pysam.AlignmentFile(bam_file, "wb", header=header) as out_bam:
    # Open FASTQ files
    with open(r1_file, "r") as f1, open(r2_file, "r") as f2:
        while True:
            # Read 4 lines at a time from R1
            r1_header = f1.readline().strip()
            if not r1_header:
                break
            r1_seq = f1.readline().strip()
            f1.readline()  # +
            f1.readline()  # quality

            # Read 4 lines at a time from R2
            r2_header = f2.readline().strip()
            r2_seq = f2.readline().strip()
            f2.readline()
            f2.readline()

            # Create synthetic alignment for R1
            a1 = pysam.AlignedSegment()
            a1.query_name = r1_header[1:]  # remove @
            a1.query_sequence = r1_seq
            a1.flag = 99  # paired, proper pair, first in pair
            a1.reference_id = 0
            a1.reference_start = 0
            a1.mapping_quality = 255
            a1.cigar = [(0, len(r1_seq))]  # M operation
            a1.next_reference_id = 0
            a1.next_reference_start = 0
            a1.template_length = len(r1_seq)

            # Create synthetic alignment for R2
            a2 = pysam.AlignedSegment()
            a2.query_name = r2_header[1:]
            a2.query_sequence = r2_seq
            a2.flag = 147  # paired, proper pair, second in pair
            a2.reference_id = 0
            a2.reference_start = 0
            a2.mapping_quality = 255
            a2.cigar = [(0, len(r2_seq))]
            a2.next_reference_id = 0
            a2.next_reference_start = 0
            a2.template_length = len(r2_seq)

            # Write to BAM
            out_bam.write(a1)
            out_bam.write(a2)

print(f"Generated BAM file: {bam_file}")
