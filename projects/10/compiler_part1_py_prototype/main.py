import argparse

from pathlib import Path
from jackanalyser import JackAnalyser


def main():
    argumentParser = argparse.ArgumentParser()
    argumentParser.add_argument("jackProgPath")
    
    jackProgPath = Path(argumentParser.parse_args().jackProgPath)

    jackAnalyser = JackAnalyser(jackProgPath)
    jackAnalyser.analyse()

if __name__ == '__main__':
    main()
