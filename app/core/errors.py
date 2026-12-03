"""Exceções de aplicação mapeadas para respostas HTTP."""


class RecursoNaoEncontrado(Exception):
    """Indica que o recurso solicitado não existe (HTTP 404)."""


class RegraDeNegocioViolada(Exception):
    """Indica que a operação viola uma regra do domínio (HTTP 400)."""


class ParametroInvalido(Exception):
    """Indica um parâmetro de consulta inválido, como ordenação por campo desconhecido (HTTP 400)."""
