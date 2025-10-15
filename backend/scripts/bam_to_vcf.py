import subprocess
import os

# Paths (note the ../)
bam_file = "../data/synthetic.bam"
ref_fasta = "../data/synthetic_ref.fasta"
vcf_file = "../data/synthetic.vcf"

# 1. Create a simple reference FASTA if it doesn't exist
if not os.path.exists(ref_fasta):
    with open(ref_fasta, "w") as f:
        f.write(">chr1\n")
        f.write("A"*1000 + "\n")  # synthetic chromosome sequence of length 1000

# 2. Index the reference
subprocess.run(["samtools", "faidx", ref_fasta])

# 3. Generate BCF from BAM using bcftools mpileup
bcf_file = "../data/synthetic.bcf"
subprocess.run([
    "bcftools", "mpileup",
    "-f", ref_fasta,
    "-o", bcf_file,
    "-O", "b",  # output BCF
    bam_file
])

# 4. Call variants to create VCF
subprocess.run([
    "bcftools", "call",
    "-mv",      # -m: multiallelic caller, -v: output variant sites only
    "-O", "v",  # output VCF
    "-o", vcf_file,
    bcf_file
])

print(f"Generated VCF file: {vcf_file}")
