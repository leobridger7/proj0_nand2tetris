import html

from contextlib import contextmanager
from jacktokeniser import TokenType, JackTokeniser


class CompilationEngine:

    OP_CHAR = ['+', '-', '*', '/', '&', '|', '<', '>', '=']
    UNARY_OP_CHAR = ['-', '~']

    def __init__(self, jackFile, outputFile):
        self.jackTokeniser = JackTokeniser(jackFile)
        self.outputFile = outputFile
        self.outputLines = []

    def compile(self):
        self.outputLines = []
        self.jackTokeniser.advance()
        self.compileClass()
        with open(self.outputFile, "w", encoding="utf-8") as file:
            file.write("\n".join(self.outputLines) + "\n")

    @contextmanager
    def _wrapXml(self, tag):
        self.outputLines.append(f"<{tag}>")
        yield
        self.outputLines.append(f"</{tag}>")

    def _eatToken(self, expectedTokenType=None, validTokenValues=None):
        tokenType = self.jackTokeniser.tokenType()
        match tokenType:
            case TokenType.KEYWORD:
                tokenVal = self.jackTokeniser.keyword()
            case TokenType.SYMBOL:
                tokenVal = self.jackTokeniser.symbol()
            case TokenType.IDENTIFIER:
                tokenVal = self.jackTokeniser.identifier()
            case TokenType.INT_CONST:
                tokenVal = self.jackTokeniser.intVal()
            case TokenType.STRING_CONST:
                tokenVal = self.jackTokeniser.stringVal()

        if expectedTokenType and (expectedTokenType != tokenType):
            raise ValueError(f"Unexpected token type found, expected - {expectedTokenType}, found - {tokenType}")
        
        if validTokenValues and (tokenVal not in validTokenValues):
            raise ValueError(f"Unexpected token tokenValue found, valid - {validTokenValues}, found - {tokenVal}")

        escapedVal = html.escape(str(tokenVal), quote=False).replace('"', "&quot;")
        self.outputLines.append(f"<{tokenType.value}> {escapedVal} </{tokenType.value}>")
        
        if self.jackTokeniser.hasMoreTokens():
            self.jackTokeniser.advance()

    def _eatKeyword(self, *keywords):
        self._eatToken(expectedTokenType=TokenType.KEYWORD, validTokenValues=(keywords or None))

    def _eatSymbol(self, *symbols):
        self._eatToken(expectedTokenType=TokenType.SYMBOL, validTokenValues=(symbols or None))

    def _eatIdentifier(self, *identifiers):
        self._eatToken(expectedTokenType=TokenType.IDENTIFIER, validTokenValues=(identifiers or None))

    def _eatIntConstant(self):
        self._eatToken(expectedTokenType=TokenType.INT_CONST)

    def _eatStringConstant(self):
        self._eatToken(expectedTokenType=TokenType.STRING_CONST)

    def _eatType(self):
        tokenType = self.jackTokeniser.tokenType()
        if tokenType == TokenType.KEYWORD:
            self._eatToken(
                expectedTokenType=TokenType.KEYWORD,
                validTokenValues=["int", "char", "boolean"]
            )
        elif tokenType == TokenType.IDENTIFIER:
            self._eatToken(expectedTokenType=TokenType.IDENTIFIER)
        else:
            raise ValueError(f"Expected a valid type (int, char, boolean, or className), found {tokenType}")

    def _isKeyword(self, *keywords):
        return (self.jackTokeniser.tokenType() == TokenType.KEYWORD and
                self.jackTokeniser.keyword() in keywords)

    def _isSymbol(self, *symbols):
        return (self.jackTokeniser.tokenType() == TokenType.SYMBOL and
                self.jackTokeniser.symbol() in symbols)

    def _isIdentifier(self):
        return (self.jackTokeniser.tokenType() == TokenType.IDENTIFIER)

    def _isIntConstant(self):
        return (self.jackTokeniser.tokenType() == TokenType.INT_CONST)

    def _isStringConstant(self):
        return (self.jackTokeniser.tokenType() == TokenType.STRING_CONST)

    def compileClass(self):
        with self._wrapXml("class"):
            self._eatKeyword("class")
            self._eatIdentifier()
            self._eatSymbol("{")
            while (self._isKeyword("static", "field")):
                self.compileClassVarDec()
            while (self._isKeyword("constructor", "function", "method")):
                self.compileSubroutine()
            self._eatSymbol("}")

    def compileClassVarDec(self):
        with self._wrapXml("classVarDec"):
            self._eatKeyword("static", "field")
            self._eatType()
            self._eatIdentifier()
            while (self._isSymbol(",")):
                self._eatSymbol(",")
                self._eatIdentifier()
            self._eatSymbol(";")

    def compileSubroutine(self):
        with self._wrapXml("subroutineDec"):
            self._eatKeyword("constructor", "function", "method")
            if (self._isKeyword("void")):
                self._eatKeyword("void")
            else:
                self._eatType()
            self._eatIdentifier()
            self._eatSymbol("(")
            self.compileParameterList()
            self._eatSymbol(")")
            with self._wrapXml("subroutineBody"):
                self._eatSymbol("{")
                while (self._isKeyword("var")):
                    self.compileVarDec()
                self.compileStatements()
                self._eatSymbol("}")

    def compileParameterList(self):
        with self._wrapXml("parameterList"):
            if not (self._isSymbol(")")):
                self._eatType()
                self._eatIdentifier()
                while (self._isSymbol(",")):
                    self._eatSymbol(",")
                    self._eatType()
                    self._eatIdentifier()

    def compileVarDec(self):
        with self._wrapXml("varDec"):
            self._eatKeyword("var")
            self._eatType()
            self._eatIdentifier()
            while (self._isSymbol(",")):
                self._eatSymbol(",")
                self._eatIdentifier()
            self._eatSymbol(";")

    def compileStatements(self):
        with self._wrapXml("statements"):
            while(self._isKeyword("let", "if", "while", "do", "return")):
                if self._isKeyword("let"):
                    self.compileLet()
                elif self._isKeyword("if"):
                    self.compileIf()
                elif self._isKeyword("while"):
                    self.compileWhile()
                elif self._isKeyword("do"):
                    self.compileDo()
                elif self._isKeyword("return"):
                    self.compileReturn()

    def compileDo(self):
        with self._wrapXml("doStatement"):
            self._eatKeyword("do")
            self._eatIdentifier()
            if self._isSymbol("."):
                self._eatSymbol(".")
                self._eatIdentifier()
            self._eatSymbol("(")
            self.compileExpressionList()
            self._eatSymbol(")")
            self._eatSymbol(";")

    def compileLet(self):
        with self._wrapXml("letStatement"):
            self._eatKeyword("let")
            self._eatIdentifier()
            if self._isSymbol("["):
                self._eatSymbol("[")
                self.compileExpression()
                self._eatSymbol("]")
            self._eatSymbol("=")
            self.compileExpression()
            self._eatSymbol(";")

    def compileWhile(self):
        with self._wrapXml("whileStatement"):
            self._eatKeyword("while")
            self._eatSymbol("(")
            self.compileExpression()
            self._eatSymbol(")")
            self._eatSymbol("{")
            self.compileStatements()
            self._eatSymbol("}")

    def compileReturn(self):
        with self._wrapXml("returnStatement"):
            self._eatKeyword("return")
            if not self._isSymbol(";"):
                self.compileExpression()
            self._eatSymbol(";")

    def compileIf(self):
        with self._wrapXml("ifStatement"):
            self._eatKeyword("if")
            self._eatSymbol("(")
            self.compileExpression()
            self._eatSymbol(")")
            self._eatSymbol("{")
            self.compileStatements()
            self._eatSymbol("}")
            if self._isKeyword("else"):
                self._eatKeyword("else")
                self._eatSymbol("{")
                self.compileStatements()
                self._eatSymbol("}")

    def compileExpression(self):
        with self._wrapXml("expression"):
            self.compileTerm()
            while self._isSymbol(*self.OP_CHAR):
                self._eatSymbol(*self.OP_CHAR)
                self.compileTerm()

    def compileTerm(self):
        with self._wrapXml("term"):
            if self._isIntConstant():
                self._eatIntConstant()
            elif self._isStringConstant():
                self._eatStringConstant()
            elif self._isKeyword("true", "false", "null", "this"):
                self._eatKeyword()
            elif self._isIdentifier():
                self._eatIdentifier()
                if self._isSymbol("["):
                    self._eatSymbol("[")
                    self.compileExpression()
                    self._eatSymbol("]")
                elif self._isSymbol("("):
                    self._eatSymbol("(")
                    self.compileExpressionList()
                    self._eatSymbol(")")
                elif self._isSymbol("."):
                    self._eatSymbol(".")
                    self._eatIdentifier()
                    self._eatSymbol("(")
                    self.compileExpressionList()
                    self._eatSymbol(")")
            elif self._isSymbol("("):
                self._eatSymbol("(")
                self.compileExpression()
                self._eatSymbol(")")
            elif self._isSymbol(*self.UNARY_OP_CHAR):
                self._eatSymbol()
                self.compileTerm()
            else:
                raise ValueError(f"Term not recognised")

    def compileExpressionList(self):
        with self._wrapXml("expressionList"):
            if not self._isSymbol(")"):
                self.compileExpression()
                while self._isSymbol(","):
                    self._eatSymbol(",")
                    self.compileExpression()
