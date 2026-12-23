import os

from parser import CommandType


class CodeWriter:

    def __init__(self, filePath):
        self.file = open(filePath, "w")
        self.fileName = None
        self.functionName = None
        self.labelCount = 0
        self.callCount = 0

    def _getFlowControlLabel(self, label):
        return f"{self.functionName}${label}" if self.functionName else label

    def _getReturnAddrLabel(self):
        return (self.functionName if self.functionName else "null") + "$ret." + str(self.callCount)

    def _getFunctionCallLabel(self, functionName):
        return functionName

    def setFileName(self, fileName):
        self.fileName = os.path.splitext(os.path.basename(fileName))[0]

    def writeInit(self):
        instructions = [
            "@256",
            "D=A",
            "@SP",
            "M=D"
        ]
        self.file.write("\n".join(instructions) + "\n")
        self.writeCall("Sys.init", 0)
        
    def writeLabel(self, label):
        self.file.write("(" + self._getFlowControlLabel(label) + ")\n")

    def writeGoto(self, label):
        instructions = [
            "@" + self._getFlowControlLabel(label),
            "0;JMP"
        ]
        self.file.write("\n".join(instructions) + "\n")

    def writeIf(self, label):
        instructions = [
            "@SP",
            "AM=M-1",
            "D=M",
            "@" + self._getFlowControlLabel(label),
            "D;JNE"
        ]
        self.file.write("\n".join(instructions) + "\n")

    def writeCall(self, functionName, numArgs):
        """
        The following shall happen upon a call command. These activies store the current
        functions 'world' onto the stack, and some set up for the incoming function.
        
            1) push the return address
            2) push the current functions 'world' onto the stack (LCL, ARG, THIS, THAT)
            3) set LCL and ARG to new values (for the next function to run)
            4) jump to the the next function
            5) add a label for the return address
        """
        def pushToStack(sym, is_pointer=True):
            return [
                f"@{sym}",
                "D=M" if is_pointer else "D=A",
                "@SP",
                "A=M",
                "M=D",
                "@SP",
                "M=M+1"
            ]

        instructions = [
            *pushToStack(self._getReturnAddrLabel(), is_pointer=False),
            *pushToStack("LCL"),
            *pushToStack("ARG"),
            *pushToStack("THIS"),
            *pushToStack("THAT"),
            
            "@SP",
            "D=M",
            "@LCL",
            "M=D",

            "@SP",
            "D=M",
            f"@{numArgs}",
            "D=D-A",
            "@5",
            "D=D-A",
            "@ARG",
            "M=D",

            f"@{self._getFunctionCallLabel(functionName)}",
            "0;JMP",

            f"({self._getReturnAddrLabel()})"
        ]
        self.callCount += 1
        self.file.write("\n".join(instructions) + "\n")

    def writeFunction(self, functionName, numVars):
        """
        The following shall happen on a function command. This initialises the local variable segment
        to 0s. Note this works because on the call command, LCL was set to equal the SP. So as elements
        are pushed, the SP moves but LCL remains fixed at these pushed elements.

            1) add a label for the function
            2) push 0, for the number of local variables the function takes.
        """
        instructions = [f"({self._getFunctionCallLabel(functionName)})"] + [
            "@0",
            "D=A",
            "@SP",
            "A=M",
            "M=D",
            "@SP",
            "M=M+1"
        ] * int(numVars)

        self.file.write("\n".join(instructions) + "\n")
        self.functionName = functionName

    def writeReturn(self):
        """
        The following shall happen on a return call. 

            1) LCL stored in temp variable ('FRAME')
            2) return address stored in temp variable ('RET')
            3) re position the return value to the start of the arg section
            4) restore stack pointer
            5) pop the caller functions 'world' back (popping LCL, ARG, THIS, THAT)
            5) goto return address
        """
        
        instructions = [
            "@LCL",
            "D=M",
            "@R13",
            "M=D",
            
            "@5",
            "A=D-A",
            "D=M",
            "@R14",
            "M=D",

            "@SP",
            "A=M-1",
            "D=M",
            "@ARG",
            "A=M",
            "M=D",

            "@ARG",
            "D=M+1",
            "@SP",
            "M=D",

            "@R13",
            "AM=M-1",
            "D=M",
            "@THAT",
            "M=D",

            "@R13",
            "AM=M-1",
            "D=M",
            "@THIS",
            "M=D",

            "@R13",
            "AM=M-1",
            "D=M",
            "@ARG",
            "M=D",

            "@R13",
            "AM=M-1",
            "D=M",
            "@LCL",
            "M=D",

            "@R14",
            "A=M",
            "0;JMP"
        ]
        self.file.write("\n".join(instructions) + "\n")

    def writeArithmetic(self, command):

        commandToJmp = {
            "eq": "JEQ",
            "gt": "JGT",
            "lt": "JLT"
        }

        if command == "add":
            instructions = [
                "@SP",
                "AM=M-1",
                "D=M",
                "A=A-1",
                "M=D+M"
            ]
        elif command == "sub":
            instructions = [ 
                "@SP",
                "AM=M-1",
                "D=M",
                "A=A-1",
                "M=M-D"
            ]
        elif command == "neg":
            instructions = [ 
                "@SP",
                "A=M-1",
                "M=-M"
            ]
        elif command == "eq" or command == "gt" or command == "lt":
            instructions = [ 
                "@SP",
                "AM=M-1",
                "D=M",
                "A=A-1",
                "D=M-D",

                f"@TRUE_{self.labelCount}",
                f"D;{commandToJmp[command]}",

                # (otherwise false)
                "@SP",
                "A=M",
                "A=A-1",
                "M=0",
                f"@END_{self.labelCount}",
                "0;JMP",

                f"(TRUE_{self.labelCount})",
                "@SP",
                "A=M",
                "A=A-1",
                "M=-1",

                f"(END_{self.labelCount})",
            ]
            self.labelCount += 1
        elif command == "and":
            instructions = [ 
                "@SP",
                "AM=M-1",
                "D=M",
                "A=A-1",
                "M=D&M"
            ]
        elif command == "or":
            instructions = [ 
                "@SP",
                "AM=M-1",
                "D=M",
                "A=A-1",
                "M=D|M"
            ]
        elif command == "not":
            instructions = [ 
                "@SP",
                "A=M-1",
                "M=!M"             
            ]
        else:
            raise ValueError(f"Unknown arithmetic command: '{command}'")

        self.file.write("\n".join(instructions) + "\n")

    def writePushPop(self, pushPop, segment, index):
        
        segmentToSym = {
            "local": "LCL",
            "argument": "ARG",
            "this": "THIS",
            "that": "THAT"
        }

        indexToSymbol = {
            "0": "THIS",
            "1": "THAT"
        }

        if pushPop == CommandType.C_PUSH:
        
            loadDInstructions = [
                "@SP",
                "A=M",
                "M=D",
                "@SP",
                "M=M+1"
            ]

            match segment:
                case "local" | "argument" | "this" | "that":
                    instructions = [
                        f"@{index}",
                        "D=A",
                        f"@{segmentToSym[segment]}",
                        "A=M",
                        "A=D+A",
                        "D=M",
                        *loadDInstructions
                    ]
                case "temp":
                    instructions = [
                        f"@{5 + int(index)}",
                        "D=M",
                        *loadDInstructions
                    ]
                case "pointer":
                    instructions = [
                        f"@{indexToSymbol[index]}",
                        "D=M",
                        *loadDInstructions
                    ]
                case "static":
                    instructions = [
                        f"@{self.fileName}.{index}",
                        "D=M",
                        *loadDInstructions
                    ]
                case "constant":
                    instructions = [
                        f"@{index}",
                        "D=A",
                        *loadDInstructions
                    ]
            
        else:

            loadDInstructions = [
                "@SP",
                "AM=M-1",
                "D=M",
            ]

            match segment:
                case "local" | "argument" | "this" | "that":
                    instructions = [
                        f"@{index}",
                        "D=A",
                        f"@{segmentToSym[segment]}",
                        "A=M",
                        "D=D+A",
                        "@R13",
                        "M=D",
                        *loadDInstructions,
                        "@R13",
                        "A=M",
                        "M=D"
                    ]
                case "temp":
                    instructions = [
                        *loadDInstructions,
                        f"@{5 + int(index)}",
                        "M=D",
                    ]
                case "pointer":
                    instructions = [
                        *loadDInstructions,
                        f"@{indexToSymbol[index]}",
                        "M=D"
                    ]
                case "static":
                    instructions = [
                        *loadDInstructions,
                        f"@{self.fileName}.{index}",
                        "M=D",
                    ]
                case "constant":
                    raise ValueError("unable to pop to constant")

        self.file.write("\n".join(instructions) + "\n")

    def close(self):
        self.file.close()
