#!/bin/sh
# Verify cited upstream files against the pinned commit
# 0085a1ff885d6a446369cf73a4430f75af22be55 by SHA-256 digest and anchor line.
# Usage: bash verify-upstream-pin.sh <upstream-checkout-dir>
# Invoke via bash/sh explicitly: a web upload may drop the executable bit.
set -eu

UP="${1:-${UPSTREAM_DIR:-}}"
if [ -z "$UP" ] || [ ! -d "$UP" ]; then
    echo "PIN-SKIP: no upstream checkout supplied (arg or UPSTREAM_DIR)"
    exit 0
fi

cd "$UP"
sha256sum -c - <<'EOF'
d32c6566e165080e908da0c696245853b581e02f1e817486f278b05e58d4faad  include/xrpl/protocol/Fees.h
a2457d6e70129bf87e9b4fc27b96ba121302d3954609a9de7c496b22fe415b70  src/libxrpl/ledger/View.cpp
30f4a21e22e99d8e068f7a66052ba36dfe229c1522501c9adf85ebc77c34ca83  include/xrpl/ledger/View.h
f117965cc42ff06783da8a008a84e07db22422415016d2e82a4aa01321e85c30  src/libxrpl/ledger/PaymentSandbox.cpp
158e5a648c91c438927a57f286a4e70cda6c49e37ee8b77dcaeb5015636beae9  include/xrpl/ledger/PaymentSandbox.h
8c56833ab46470050f355c06efec642ed4054209ffcb63084aca9da734f82516  src/xrpld/app/ledger/Ledger.cpp
e7a18a4739593f507074e0e4de808b471e6f255bd2d0e71551558bb25b1e2498  src/xrpld/core/Config.h
eaf93c4dcc56d86e58be51d1acab71c90e3f64fc4bc79806882a5458d62c20e3  include/xrpl/protocol/detail/sfields.macro
8efdbc3aa00c352d71329ed312992dc5cabc1ad48f0ded7710785efc530f506c  src/xrpld/app/tx/detail/SetTrust.cpp
128ec89da3207db131c7e53727d572f5538ed814734f36630e9b1da925ce92b5  src/xrpld/app/tx/detail/CreateTicket.cpp
b19b9c620991deb216f36cb275a61444b88b5a2a5c861b7ef2e5dc29d000343d  src/xrpld/app/tx/detail/SetSignerList.cpp
1244e9bce36d7f69734ac8743ce53d50e49712e0bd73484c8e28c82deba44f5f  src/xrpld/app/tx/detail/Payment.cpp
efe6dbe86e0d8fbd019d99f284bd2c855a2cf2b6c1cb31e21e121a801615d87f  src/xrpld/app/tx/detail/AMMWithdraw.cpp
96a232c583573efc10de6684dd0388f5fdb604275361a8376d7fbb0c4a37babd  src/libxrpl/protocol/TER.cpp
EOF

anchor() {
    file="$1"; line="$2"; text="$3"
    actual="$(sed -n "${line}p" "$file")"
    case "$actual" in
        *"$text"*) echo "anchor OK $file:$line" ;;
        *) echo "anchor FAIL $file:$line expected substring: $text"; echo "  got: $actual"; exit 1 ;;
    esac
}

anchor include/xrpl/protocol/Fees.h 32 "struct Fees"
anchor include/xrpl/protocol/Fees.h 49 "accountReserve(std::size_t ownerCount)"
anchor include/xrpl/protocol/Fees.h 51 "return reserve + ownerCount * increment;"
anchor src/xrpld/core/Config.h 72 "account_reserve{10 * DROPS_PER_XRP}"
anchor src/xrpld/core/Config.h 75 "owner_reserve{2 * DROPS_PER_XRP}"
anchor include/xrpl/protocol/detail/sfields.macro 79 "sfOwnerCount"
anchor include/xrpl/protocol/detail/sfields.macro 276 "sfReserveBaseDrops"
anchor src/libxrpl/ledger/View.cpp 659 "confineOwnerCount("
anchor src/libxrpl/ledger/View.cpp 711 "Pseudo-accounts have no reserve requirement"
anchor src/libxrpl/ledger/View.cpp 1111 "adjustOwnerCount("
anchor src/libxrpl/ledger/View.cpp 1494 "accountReserve(ownerCount + 1)"
anchor src/libxrpl/ledger/View.cpp 1589 "reserveCreate("
anchor src/libxrpl/ledger/PaymentSandbox.cpp 88 "DeferredCredits::ownerCount("
anchor src/libxrpl/ledger/PaymentSandbox.cpp 222 "PaymentSandbox::ownerCountHook"
anchor src/libxrpl/ledger/PaymentSandbox.cpp 245 "PaymentSandbox::adjustOwnerCountHook("
anchor src/xrpld/app/ledger/Ledger.cpp 228 "sfReserveBaseDrops) = config.FEES.account_reserve"
anchor src/xrpld/app/ledger/Ledger.cpp 639 "sfReserveBase"
anchor src/xrpld/app/ledger/Ledger.cpp 651 "sfReserveBaseDrops"
anchor src/xrpld/app/ledger/Ledger.cpp 692 "Ledger::defaultFees"
anchor src/xrpld/app/tx/detail/SetTrust.cpp 404 "reserveCreate("
anchor src/xrpld/app/tx/detail/CreateTicket.cpp 86 "accountReserve("
anchor src/xrpld/app/tx/detail/SetSignerList.cpp 369 "newReserve"
anchor src/xrpld/app/tx/detail/Payment.cpp 642 "accountReserve(ownerCount)"
anchor src/xrpld/app/tx/detail/AMMWithdraw.cpp 598 "reserve("
anchor src/libxrpl/protocol/TER.cpp 82 "tecINSUFFICIENT_RESERVE"
anchor include/xrpl/ledger/View.h 402 "xrpLiquid("

echo "PIN VERIFICATION PASSED commit 0085a1ff885d6a446369cf73a4430f75af22be55"
