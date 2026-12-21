from parser import CommandType


class CodeWriter:

    def __init__(self, filePath):
        self.file = open(filePath, "w")
        self.fileName = None
        self.labelCounter = 0

    def setFileName(self, fileName):
        self.fileName = fileName

    def writeInit():
        pass
        
    def writeLabel(self, label):
        self.file.write(f"({label})\n")

    def writeGoto(self, label):
        instructions = [
            f"@{label}",
            "0;JMP"
        ]
        self.file.write("\n".join(instructions) + "\n")

    def writeIf(self, label):
        instructions = [
            "@SP",
            "AM=M-1",
            "D=M",
            f"@{label}",
            "D;JNE"
        ]
        self.file.write("\n".join(instructions) + "\n")

    def writeFunction(functionName, numVars):
        pass

    def writeCall(functionName, numArgs):
        pass

    def writeReturn():
        pass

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

                f"@TRUE_{self.labelCounter}",
                f"D;{commandToJmp[command]}",

                # (otherwise false)
                "@SP",
                "A=M",
                "A=A-1",
                "M=0",
                f"@END_{self.labelCounter}",
                "0;JMP",

                f"(TRUE_{self.labelCounter})",
                "@SP",
                "A=M",
                "A=A-1",
                "M=-1",

                f"(END_{self.labelCounter})",
            ]
            self.labelCounter += 1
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
