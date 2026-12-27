import html

from pathlib import Path
from jacktokeniser import TokenType, JackTokeniser


class JackAnalyser:

    def __init__(self, jackProgPath):
        if jackProgPath.is_dir():
            self.jackFiles = sorted(jackProgPath.glob("*.jack"))
            self.outputDir = jackProgPath / "output"
        else:
            self.jackFiles = [jackProgPath]
            self.outputDir = jackProgPath.parent / "output"

    def analyse(self):
        self.outputDir.mkdir(parents=True, exist_ok=True)
        for jackFile in self.jackFiles:
            self._writeTokensXml(jackFile)
            # add compilation engine

    def _writeTokensXml(self, jackFile):
    
        outputTokensPath = self.outputDir / (jackFile.stem + "T.xml")

        jackTokeniser = JackTokeniser(jackFile)

        tkns = ["<tokens>"]

        while(jackTokeniser.hasMoreTokens()):
            jackTokeniser.advance()
            tokenType = jackTokeniser.tokenType()
            match tokenType:
                case TokenType.KEYWORD:
                    body = jackTokeniser.keyword()
                case TokenType.SYMBOL:
                    body = jackTokeniser.symbol()
                case TokenType.IDENTIFIER:
                    body = jackTokeniser.identifier()
                case TokenType.INT_CONST:
                    body = jackTokeniser.intVal()
                case TokenType.STRING_CONST:
                    body = jackTokeniser.stringVal()
            tkns.append(f"<{tokenType.value}> {html.escape(str(body), quote=True)} </{tokenType.value}>")

        tkns.append("</tokens>")

        with open(outputTokensPath, "w", encoding="utf-8") as tknFile:
            tknFile.write("\n".join(tkns) + "\n")
