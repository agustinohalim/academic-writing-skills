"""The usage error of the response-letter check: an input it cannot use (a file it cannot read, a
response letter with neither a response table nor a comment block, an output file it cannot write). check_response.main turns
it into exit status 2."""


class ResponseInputError(Exception):
    pass
