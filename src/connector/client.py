from datetime import datetime
import time
from typing import TypeVar

from connector.protocol import (
    ADVANCE_SALE_POINTER,
    BLACKLIST_IDENTIFIER,
    CLEAR_IDENTIFIERS,
    DELETE_IDENTIFIER,
    GET_CLOCK,
    GET_IDENTIFIER,
    GET_REFUELLING_PAF1,
    GET_UNIT_PRICE,
    GET_STATUS,
    SET_CLOCK,
    SET_IDENTIFIER,
    SET_UNIT_PRICE,
    SET_UNIT_PRICE_EXTENDED,
    list_nozzle_codes,
)
from connector.transport import TcpTransport
from connector.types import BatchCommandResult, BatchIdentifierResult, BatchPriceResult, BlacklistResult, ClockResult, CommandResult, IdentifierDeletionResult, IdentifierResult, Operation, PriceResult, RefuellingPaf1Result

TResult = TypeVar("TResult", bound=CommandResult)


class AutomationClient:
    """
    Cliente principal de interação com a automação. 
    Encapsula o envio e recebimento de comandos (transport) e 
    fornece uma interface de alto nível para as operações.
    """
    def __init__(self, transport: TcpTransport):
        self.transport = transport

    def __str__(self) -> str:
        status = "connected" if self.is_connected() else "closed"
        return f"AutomationClient({self.transport.host}:{self.transport.port}, {status})"

    def __repr__(self) -> str:
        return str(self)

    def is_connected(self) -> bool:
        """
        Informa se a conexão de rede com o controlador remoto está aberta.
        """
        return self.transport.is_connected()

    def connect(self) -> None:
        """
        Estabelece ativamente a conexão de rede definida no transport (via TCP).
        """
        self.transport.connect()

    def reconnect(self) -> None:
        """
        Força a desconexão atual (se existir) e tenta reconectar novamente ao equipamento.
        """
        self.transport.reconnect()

    def close(self) -> None:
        """
        Encerra a conexão de rede (TCP socket) com o equipamento, liberando a porta.
        """
        self.transport.close()

    def execute(self, operation: Operation[TResult], *args, **kwargs) -> TResult:
        """
        Método de baixo nível que executa uma determinada Operação (Operation).
        Ele constrói o pacote de dados do protocolo, envia, aguarda resposta e 
        faz o parse do retorno para um objeto de formato seguro (TResult).
        """
        request = operation.build(*args, **kwargs)
        try:
            response = self.transport.send_receive(request)
        except Exception as exc:
            return operation.parse(request, None, success=False, error=str(exc))
        return operation.parse(request, response, success=True)

    def get_status(self) -> CommandResult:
        """
        Solicita o status geral imediato do equipamento da automação.
        """
        return self.execute(GET_STATUS)

    def get_refuelling_paf1(self) -> RefuellingPaf1Result:
        """
        Resgata da memória da automação os dados do abastecimento não coletado mais antigo.
        Formato obrigatório pelo layout PAF-1 (Brasil).
        """
        return self.execute(GET_REFUELLING_PAF1)

    def advance_sale_pointer(self) -> CommandResult:
        """
        Avança o ponteiro de coleta de abastecimentos, indicando ao equipamento 
        que o abastecimento recebido na chamada anterior já foi arquivado com sucesso.
        """
        return self.execute(ADVANCE_SALE_POINTER)

    def get_clock(self) -> ClockResult:
        """
        Lê a data e hora configuradas na placa interna da própria automação.
        """
        return self.execute(GET_CLOCK)

    def set_clock(self, date_time: datetime | None = None) -> ClockResult:
        """
        Define ou atualiza a data e hora interna da placa do equipamento.
        :param date_time: data a ser preenchida. Caso não informada, envia o relógio atual do PC.
        """
        return self.execute(SET_CLOCK, date_time)

    def get_unit_price(self, nozzle: str, extended: bool = False) -> PriceResult:
        """
        Obtém os preços unitários configurados para um determinado bico (nozzle).
        :param nozzle: Código do bico na memória (ex: "04", "45", etc.).
        :param extended: Se a automação suporta resposta estendida para leitura de preços adicionais (débito/PIX).
        """
        return self.execute(GET_UNIT_PRICE, nozzle, extended=extended)

    def get_unit_prices(
        self,
        nozzles: list[str] | tuple[str, ...] | None = None,
        extended: bool = False,
        sleep_between: float = 0.05,
        stop_on_error: bool = False,
        max_channels: int = 12,
    ) -> BatchPriceResult:
        """
        Lê e consolida agressivamente os preços unitários de múltiplos bicos informados num único pacote.
        :param nozzles: Lista de bicos a consultar. Se `None`, descobrirá automaticamente.
        :param sleep_between: Pausa intencional (segundos) entre as coletas para não derrubar a placa.
        """
        nozzles = list(nozzles) if nozzles is not None else list_nozzle_codes(max_channels=max_channels)
        results: dict[str, PriceResult] = {}
        succeeded = 0
        failed = 0

        for nozzle in nozzles:
            result = self.get_unit_price(nozzle, extended=extended)
            results[nozzle] = result

            if result.success:
                succeeded += 1
            else:
                failed += 1
                if stop_on_error:
                    total = succeeded + failed
                    return BatchPriceResult(
                        success=False,
                        total=total,
                        succeeded=succeeded,
                        failed=failed,
                        results=results,
                    )

            if sleep_between > 0:
                time.sleep(sleep_between)

        total = succeeded + failed
        return BatchPriceResult(
            success=failed == 0,
            total=total,
            succeeded=succeeded,
            failed=failed,
            results=results,
        )

    def get_all_unit_prices(
        self,
        extended: bool = False,
        sleep_between: float = 0.05,
        stop_on_error: bool = False,
        max_channels: int = 12,
    ) -> BatchPriceResult:
        """
        Coleta e avalia de uma vez só todos os preços de unitários para todos os 
        bicos passíveis da automação inteira.
        """
        return self.get_unit_prices(
            nozzles=None,
            extended=extended,
            sleep_between=sleep_between,
            stop_on_error=stop_on_error,
            max_channels=max_channels,
        )

    def set_unit_price(self, nozzle: str, price: int | str, level: int = 0) -> CommandResult:
        """
        Atualiza nominalmente o preço unitário nativo/crédito no quadro de preços da automação.
        :param nozzle: código do bico.
        :param price: quantia financeira bruta para escrita no formato protocolo.
        :param level: nível primário (0 para dinheiro, 1 para crédito em hardwares antigos)
        """
        return self.execute(SET_UNIT_PRICE, nozzle, price, level)

    def set_unit_price_extended(self, nozzle: str, price: int | str, level: int = 0) -> CommandResult:
        """
        Atualiza o preço unitário em painéis avançados (formato estendido).
        Permite ajustar múltiplos níveis de faturamento dependendo do hardware (débito).
        """
        return self.execute(SET_UNIT_PRICE_EXTENDED, nozzle, price, level)

    def set_identifier(
        self,
        tag: str,
        control: str,
        shifta_init: str = "0000",
        shifta_end: str = "0000",
        shiftb_init: str = "0000",
        shiftb_end: str = "0000",
    ) -> IdentifierResult:
        """
        Armazena em memória um Identificador de frentista ou de condutor na bomba (ex: iButton).
        :param tag: Número serial único do dispositivo colado no iButton.
        :param control: Byte de política de restrição (se iButton libera abastecimento ou não).
        """
        return self.execute(
            SET_IDENTIFIER,
            tag,
            control,
            shifta_init=shifta_init,
            shifta_end=shifta_end,
            shiftb_init=shiftb_init,
            shiftb_end=shiftb_end,
        )

    def delete_identifier(
        self,
        tag: str,
        control: str,
        position: int | str,
    ) -> IdentifierDeletionResult:
        """
        Remove individualmente a validade de um identificador salvo previamente
        liberando a "position" da memória para novo uso.
        """
        return self.execute(
            DELETE_IDENTIFIER,
            tag,
            control,
            position,
        )

    def clear_identifiers(self) -> CommandResult:
        """
        Aviso perigoso: Remove todos os apontamentos de identificadores salvos na 
        memória do dispositivo, esvaziando a tabela do controlador remoto.
        """
        return self.execute(CLEAR_IDENTIFIERS)

    def get_identifier(self, position: int | str) -> IdentifierResult:
        """
        Busca em slot o registro ou tag armazenada numa certa posição da memória (índice lógico).
        """
        return self.execute(GET_IDENTIFIER, position)

    def get_identifiers(
        self,
        start: int = 0,
        count: int | None = None,
        sleep_between: float = 0.05,
        stop_on_error: bool = False,
    ) -> BatchIdentifierResult:
        """
        Retorna em massa os identificadores instalados dentro de um intervalo da memória.
        """
        results: dict[str, IdentifierResult] = {}
        succeeded = 0
        failed = 0

        first_result = self.get_identifier(start)
        position_key = str(start).zfill(6)
        results[position_key] = first_result

        if first_result.success:
            succeeded += 1
        else:
            failed += 1
            total = succeeded + failed
            return BatchIdentifierResult(
                success=False,
                total=total,
                succeeded=succeeded,
                failed=failed,
                results=results,
            )

        total_identifiers = int(first_result.total or "0")
        if count is None:
            if start == 0:
                positions = range(1, total_identifiers + 1)
            else:
                positions = range(start + 1, total_identifiers + 1)
        else:
            end = start + count
            positions = range(start + 1, end)

        for position in positions:
            if sleep_between > 0:
                time.sleep(sleep_between)

            result = self.get_identifier(position)
            position_key = str(position).zfill(6)
            results[position_key] = result

            if result.success:
                succeeded += 1
            else:
                failed += 1
                if stop_on_error:
                    total = succeeded + failed
                    return BatchIdentifierResult(
                        success=False,
                        total=total,
                        succeeded=succeeded,
                        failed=failed,
                        results=results,
                    )

        total = succeeded + failed
        return BatchIdentifierResult(
            success=failed == 0,
            total=total,
            succeeded=succeeded,
            failed=failed,
            results=results,
        )

    def blacklist_identifier(self, tag: str) -> BlacklistResult:
        """
        Adiciona bloqueio operacional estrito impedindo que um identificador libere abastecimento.
        """
        return self.execute(BLACKLIST_IDENTIFIER, tag, mode="b")

    def blacklist_identifiers(
        self,
        tags: list[str] | tuple[str, ...],
        sleep_between: float = 1.0,
        stop_on_error: bool = False,
    ) -> BatchCommandResult:
        """
        Sobe a lista inteira de TAGs na placa de automação que precisam ser bloqueados do sistema (Inativação).
        """
        results: dict[str, list[CommandResult]] = {}
        succeeded = 0
        failed = 0

        for tag in tags:
            result = self.blacklist_identifier(tag)
            results[tag] = [result]

            if result.success:
                succeeded += 1
            else:
                failed += 1
                if stop_on_error:
                    total = succeeded + failed
                    return BatchCommandResult(
                        success=False,
                        total=total,
                        succeeded=succeeded,
                        failed=failed,
                        results=results,
                    )

            if sleep_between > 0:
                time.sleep(sleep_between)

        total = succeeded + failed
        return BatchCommandResult(
            success=failed == 0,
            total=total,
            succeeded=succeeded,
            failed=failed,
            results=results,
        )

    def unblacklist_identifier(self, tag: str) -> BlacklistResult:
        """
        Remove um TAG isolado da lista de banimento/Blacklist da placa de automação remoto.
        """
        return self.execute(BLACKLIST_IDENTIFIER, tag, mode="l")

    def unblacklist_identifiers(
        self,
        tags: list[str] | tuple[str, ...],
        sleep_between: float = 1.0,
        stop_on_error: bool = False,
    ) -> BatchCommandResult:
        """
        Destrava para liberação (Remove da Blacklist local) múltiplos registros em fila de tags.
        """
        results: dict[str, list[CommandResult]] = {}
        succeeded = 0
        failed = 0

        for tag in tags:
            result = self.unblacklist_identifier(tag)
            results[tag] = [result]

            if result.success:
                succeeded += 1
            else:
                failed += 1
                if stop_on_error:
                    total = succeeded + failed
                    return BatchCommandResult(
                        success=False,
                        total=total,
                        succeeded=succeeded,
                        failed=failed,
                        results=results,
                    )

            if sleep_between > 0:
                time.sleep(sleep_between)

        total = succeeded + failed
        return BatchCommandResult(
            success=failed == 0,
            total=total,
            succeeded=succeeded,
            failed=failed,
            results=results,
        )

    def clear_blacklist(self) -> BlacklistResult:
        """
        Exclui a tabela universal de bloqueios da placa da pista, permitindo qualquer novo TAG fluir.
        """
        return self.execute(BLACKLIST_IDENTIFIER, None, mode="c")

    @staticmethod
    def _normalize_price_levels(levels: list[int | str | None] | tuple[int | str | None, ...]) -> dict[int, int | str]:
        """
        Converte uma lista indexada estática de tipos de preços num dicinário
        limpo de chaves úteis. Normalizador auxiliar logico.
        """
        normalized: dict[int, int | str] = {}
        for index, value in enumerate(levels):
            if value is None:
                continue
            normalized[index] = value
        return normalized

    def set_unit_prices(
        self,
        prices_by_nozzle: dict[str, list[int | str | None] | tuple[int | str | None, ...]],
        sleep_between: float = 1.0,
        stop_on_error: bool = False,
    ) -> BatchCommandResult:
        """
        Reescreve os diversos preços e seus níveis para uma vasta quantia de bicos de combustível,
        agilizando trocas rápidas multi-price diárias, em vez de exigir envio isolado.
        :param prices_by_nozzle: dicionário atrelando { "Nozzle_ID" a "ListaDePreçosPorNivel" }.
        """
        results: dict[str, list[CommandResult]] = {}
        succeeded = 0
        failed = 0

        for nozzle, levels in prices_by_nozzle.items():
            if not isinstance(levels, (list, tuple)):
                raise ValueError("Os niveis de preco devem ser informados como lista ou tupla")

            normalized_levels = self._normalize_price_levels(levels)
            nozzle_results: list[CommandResult] = []

            for level, value in normalized_levels.items():
                if level in (0, 1):
                    result = self.set_unit_price(nozzle, value, level=level)
                elif level == 2:
                    result = self.set_unit_price_extended(nozzle, value, level=level)
                else:
                    raise ValueError("Somente os niveis 0, 1 e 2 sao suportados")

                nozzle_results.append(result)
                if result.success:
                    succeeded += 1
                else:
                    failed += 1
                    if stop_on_error:
                        results[nozzle] = nozzle_results
                        total = succeeded + failed
                        return BatchCommandResult(
                            success=False,
                            total=total,
                            succeeded=succeeded,
                            failed=failed,
                            results=results,
                        )

                if sleep_between > 0:
                    time.sleep(sleep_between)

            results[nozzle] = nozzle_results

        total = succeeded + failed
        return BatchCommandResult(
            success=failed == 0,
            total=total,
            succeeded=succeeded,
            failed=failed,
            results=results,
        )


def build_tcp_client(host: str, port: int, timeout: float = 2.0) -> AutomationClient:
    """
    Função principal de atalho para se criar um AutomationClient via protocolo TCP local.
    Sintaxe ideal para desenvolvedores não criarem instâncias manuais complexas.
    :param host: IP TCP exposto.
    :param port: Porta remota liberada.
    """
    return AutomationClient(TcpTransport(host, port, timeout=timeout))
