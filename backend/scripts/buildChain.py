'''
buildChain.py
Loads tab-separated text file data onto an existing data stream on an existing multichain
Usage: $ python buildChain.py <chainName> <length_chromosome> <length_bin> <length_read> <tab-separated-data>.vcf
modified by CMB on 05/28/2020, updated for Python 3
'''

from pysam import VariantFile
import os 
import sys
import re
import time
import binascii
import argparse
import subprocess
from subprocess import Popen, PIPE

# Define global variables
chrType = -1  # 1 if of type {1, 2, ...X |Y}, 2 if of type {chr1, chr2, ... chrX|chrY}


# Creates a chain given the name of the chain and the location of the multichain program
def createChain(chainName, multichainLoc, datadir):
    hasError = 0
    createCommand = multichainLoc + 'multichain-util create {} -datadir={}'.format(chainName, datadir)
    runCommand = multichainLoc + 'multichaind {} -datadir={} -daemon'.format(chainName, datadir)

    # make the chain
    procCreate = subprocess.Popen(createCommand.split(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stdout_valc, stderr_valc = procCreate.communicate()
    if (("error" in stderr_valc.decode()) or ("ERROR" in stderr_valc.decode())):
        print("Could not create chain (probably chain already exists)")
        hasError = -1
    else:
        print("Created chain")

    # start the chain
    subprocess.call(runCommand.split())  # returns 0 whether or not it had an error
    time.sleep(1)
    return hasError


# Given a chain name and the name of the new stream, makes that stream
def makeStream(chainName, streamName, multichainLoc, datadir):
    createStreamCommand = multichainLoc + 'multichain-cli {} -datadir={} create stream {} true'.format(chainName, datadir, streamName)
    subscribeStreamCommand = multichainLoc + 'multichain-cli {} -datadir={} subscribe {}'.format(chainName, datadir, streamName)

    procCreate = subprocess.Popen(createStreamCommand.split(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    procCreate.wait()

    procSubscribe = subprocess.Popen(subscribeStreamCommand.split(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    procSubscribe.wait()


# Keys is a tuple containing keys to insert
# Data is in a form to be inserted into multichain: hex or json
def publishToStream(chainName, datadir, streamName, keys, multichainLoc, data=binascii.hexlify(b" ").decode()):
    hasError = 0
    if len(keys) < 1:
        return -1

    # concatenate keys
    keyString = '["' + keys[0] + '"'
    for key in keys[1:]:
        keyString += ',"' + key + '"'
    keyString += ']'

    if keys == "header" or keys == "chainInfo":
        keyString = keys

    publishCommand = [
        multichainLoc + 'multichain-cli',
        str(chainName),
        str('-datadir={}'.format(datadir)),
        'publish',
        str(streamName),
        str(keyString),
        str(data)
    ]
    subprocess.check_output(publishCommand, stderr=subprocess.STDOUT)

    return hasError


# Making the streams that will be used to store the file
def createChrStreams(chainName, numChromosome, multichainLoc, datadir):
    makeStream(chainName, "metaData", multichainLoc, datadir)  # stores header and other metadata
    makeStream(chainName, "allVariantData", multichainLoc, datadir)  # stores all line data
    for c in range(1, numChromosome + 1):
        makeStream(chainName, "chr" + str(c), multichainLoc, datadir)


# Map chromosome names to numbers
def determineChr(input):
    input = str(input)
    chrLookup = {
        "1": 1, "2": 2, "3": 3, "4": 4, "5": 5,
        "6": 6, "7": 7, "8": 8, "9": 9, "10": 10,
        "11": 11, "12": 12, "13": 13, "14": 14, "15": 15,
        "16": 16, "17": 17, "18": 18, "19": 19, "20": 20,
        "21": 21, "22": 22, "X": 23, "Y": 24,
        "chr1": 1, "chr2": 2, "chr3": 3, "chr4": 4, "chr5": 5,
        "chr6": 6, "chr7": 7, "chr8": 8, "chr9": 9, "chr10": 10,
        "chr11": 11, "chr12": 12, "chr13": 13, "chr14": 14, "chr15": 15,
        "chr16": 16, "chr17": 17, "chr18": 18, "chr19": 19, "chr20": 20,
        "chr21": 21, "chr22": 22, "chrX": 23, "chrY": 24
    }
    return chrLookup.get(input, -1)


def isReadWanted(qual):
    return True  # can threshold by qual score here if desired


def insertHeader(chainName, multichainLoc, data, datadir):
    vcf_in = VariantFile(data)
    header = vcf_in.header
    hed = str(header)
    hed_esc = re.sub(r'(["])', r'\"', hed)
    ss = hed_esc.splitlines(True)

    for line in ss:
        headerData = '{"json":{"header":"' + line + '"}}'
        publishToStream(chainName, datadir, "metaData", "header", multichainLoc, headerData)


def classifyReads(chainName, multichainLoc, data, datadir):
    hasError = 0
    vcf_in = VariantFile(data)
    for line in vcf_in.fetch():
        chrom = line.chrom
        pos = line.pos
        record = line.id if line.id is not None else "."
        ref = line.ref
        alt = line.alts
        qual = line.qual
        filt = list(line.filter)
        info = dict(line.info)
        form = list(line.format)
        key = list(line.samples)[0]
        sample = dict(line.samples[key])
        gt = dict(line.samples[key])['GT']

        if str(gt) == "(0, 1)":
            gt = "1"
        elif str(gt) == "(1, 1)":
            gt = "2"

        Adata = '{"json":{"CHROM":"' + str(chrom) + '", "POS":"' + str(pos) + '", "GT":"' + str(gt) + '", "ID":"' + str(record) + '", "REF":"' + str(ref) + '", "ALT":"' + str(alt) + '", "QUAL":"' + str(qual) + '", "FILTER":"' + str(filt) + '", "INFO":"' + str(info) + '", "FORMAT":"' + str(form) + '", "SAMPLEs":"' + str(sample) + '"}}'

        posKey = str(pos)
        gtKey = str(gt)
        idKey = str(record)
        keys = (posKey, gtKey, idKey)
        hasError = publishToStream(chainName, datadir, "allVariantData", keys, multichainLoc, Adata)

        insertChrom = determineChr(chrom)
        if isReadWanted(qual) and insertChrom != -1:
            streamName = "chr" + str(insertChrom)
            key1 = "POS=" + posKey
            key2 = "GT=" + gtKey
            key3 = "ID=" + idKey
            keys = (key1, key2, key3)
            hasError = publishToStream(chainName, datadir, streamName, keys, multichainLoc)

    return hasError


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("data", help="data file to store in chain")
    parser.add_argument("-lc", "--lengthChromosome", type=int, default=249000000)
    parser.add_argument("-numc", "--numChromosome", type=int, default=24)
    parser.add_argument("-cn", "--chainName", default="chain1")
    parser.add_argument("-ml", "--multichainLoc", default="")
    parser.add_argument("-dr", "--datadir", help="path to store the chain")
    args = parser.parse_args()

    print("--USING EXISTING CHAIN--")
    chain_path = os.path.join(args.datadir, args.chainName)
    if not os.path.exists(chain_path):
        sys.stderr.write(f"\nERROR: Chain {args.chainName} does not exist in {args.datadir}\n")
        quit()

    print("--STREAM CREATION / CHECK--")
    try:
        createChrStreams(args.chainName, args.numChromosome, args.multichainLoc, args.datadir)
    except subprocess.CalledProcessError:
        print("Streams probably already exist, continuing...")

    print("--PREPROCESSING--")
    insertHeader(args.chainName, args.multichainLoc, args.data, args.datadir)

    print("--INSERTING DATA--")
    classifyReads(args.chainName, args.multichainLoc, args.data, args.datadir)

    print("Data insertion complete! Chain name: " + args.chainName)

    import psutil
    process = psutil.Process(os.getpid())
    print('\n\nTotal memory in bytes:\n')
    print(process.memory_info().rss)



if __name__ == "__main__":
    main()
