# Build only in a clean context containing this file and the audited Dafny 4.10.0
# release directory and the intentbench package. BASE must be a digest-pinned, reviewed .NET 8 runtime-deps
# Linux image (glibc + ICU + OpenSSL + /usr/bin/python3), supplied by the operator.
ARG BASE
FROM ${BASE}
COPY --chmod=0555 dafny/ /opt/dafny/
COPY --chmod=0555 intentbench/ /opt/intentbench/intentbench/
USER 65534:65534
WORKDIR /tmp
ENV HOME=/tmp TMPDIR=/tmp DOTNET_CLI_TELEMETRY_OPTOUT=1
ENTRYPOINT ["/opt/dafny/dafny"]
