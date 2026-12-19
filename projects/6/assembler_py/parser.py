import re

from enum import Enum


class CommandType(Enum):
    A_COMMAND = 1
    C_COMMAND = 2
    L_COMMAND = 3


class Parser:

    commands = None
    currentCommandIndex = -1

    def __init__(self, filePath):
        """"""
        lines = []
        with open(filePath, "r") as file:
            lines = file.readlines()

        def extractCommandFromLine(line):
                line = line.split("//")[0].strip()
                return line if line else None

        self.commands = [command for line in lines if (command := extractCommandFromLine(line)) is not None]

    def reset(self):
        """"""
        self.currentCommandIndex = -1

    def hasMoreCommands(self):
        """"""
        if(self.currentCommandIndex < len(self.commands) - 1):
            return True
        else:
            return False

    def advance(self):
        """"""
        self.currentCommandIndex += 1

    def commandType(self):
        """"""
        if self.commands[self.currentCommandIndex][0] == '@':
            return CommandType.A_COMMAND
        elif self.commands[self.currentCommandIndex][0] == '(':
            return CommandType.L_COMMAND
        else:
            return CommandType.C_COMMAND

    def symbol(self):
        """"""
        if self.commands[self.currentCommandIndex][0] == '@':
            return self.commands[self.currentCommandIndex][1:]
        else:
            match = re.search(r"\((.+)\)", self.commands[self.currentCommandIndex])
            return match.group(1)

    def _splitCCommand(self):
        """"""
        comp = None
        dest = None
        jump = None
        destSplit = self.commands[self.currentCommandIndex].split('=')
        if(len(destSplit) > 1):
            dest = destSplit[0]
            remainder = destSplit[1]
        else:
            dest = None
            remainder = destSplit[0]           
        jumpSplit = remainder.split(';')
        comp = jumpSplit[0]
        if(len(jumpSplit) > 1):
            jump = jumpSplit[1]
        else:
            jump = None           

        return (comp, dest, jump)

    def comp(self):
        """"""
        return self._splitCCommand()[0]

    def dest(self):
        """"""
        return self._splitCCommand()[1]

    def jump(self):
        """"""
        return self._splitCCommand()[2]

    def getCurrentCommand(self):
        return self.commands[self.currentCommandIndex]
