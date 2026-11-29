#!/usr/bin/env python3
"""
Full-Stack Observability Pure-License Verification Script
Single Production Workload:
  - 60 Linux Infrastructure Hosts (600 containers)
  - 40 APM-Instrumented Microservice Hosts
  - 500 GB/day Logs (7 days live hot + 358 days cold/archive = 365 days)
  - 150 GB/day APM Traces & Host Metrics (no RUM, no LogsDB)
  - Pure annual list license only (excludes cloud compute/disk, S3 storage, DR, SRE headcount)

Primary Sources:
  - Datadog US Annual List Pricing: https://www.datadoghq.com/pricing/
  - Datadog APM Billing (150 GB ingested + 1M indexed spans/host/mo): https://docs.datadoghq.com/account_management/billing/apm_tracing_profiler/
  - Datadog Log Ingestion, Indexing, Flex Logs & Archive Search: https://docs.datadoghq.com/logs/
  - Elastic Sizing Standards: 1.32x expansion, 2x hot HA, 1:30 hot RAM, 1:1600 frozen RAM, 64 GB/ERU, $14,000/ERU
"""

import math

# Workload Constants
INFRA_HOSTS = 60
APM_HOSTS = 40
DAILY_LOGS_GB = 500.0
DAILY_APM_METRICS_GB = 150.0
HOT_DAYS = 7
FROZEN_DAYS = 358
DAYS_PER_YEAR = 365
MONTHS_PER_YEAR = 12

# Elastic Constants (Standard Self-Managed Enterprise, No LogsDB)
ELASTIC_EXPANSION = 1.32
ELASTIC_HOT_HA = 2
ELASTIC_HOT_RATIO = 30.0
ELASTIC_FROZEN_RATIO = 1600.0
ELASTIC_NODE_RAM_GB = 64.0
ELASTIC_ERU_PRICE_USD = 14_000.0

# Datadog US Annual List SKUs (datadoghq.com/pricing/, 0% discount)
DD_INFRA_ENT_HOST_MO = 23.0     # HOSTS-ENTERP ($15.0 for HOSTS-PRO)
DD_INFRA_PRO_HOST_MO = 15.0     # HOSTS-PRO
DD_APM_HOST_MO = 31.0           # HOSTS-APM (includes 150 GB ingested spans + 1M 15d indexed spans/host/mo)
DD_LOG_INGEST_GB = 0.10         # LOG-INGEST
DD_LOGS_7DAY_PER_M = 1.27       # LOGS-7DAY
DD_FLEX_STORED_PER_M_MO = 0.05  # FLEX-STORED-LOGS
DD_ARCHIVE_SEARCH_GB = 0.05     # LOGS-ARCHIVE-SEARCH


def verify_elastic() -> dict:
    total_daily_hot_gb = DAILY_LOGS_GB + DAILY_APM_METRICS_GB  # 650 GB/day
    hot_storage_gb = total_daily_hot_gb * ELASTIC_EXPANSION * HOT_DAYS * ELASTIC_HOT_HA  # 12,012 GB
    hot_ram_exact = hot_storage_gb / ELASTIC_HOT_RATIO  # 400.4 GB
    hot_nodes = math.ceil(hot_ram_exact / ELASTIC_NODE_RAM_GB)  # 7 nodes
    hot_ram_rounded = hot_nodes * ELASTIC_NODE_RAM_GB  # 448 GB

    # Fair boundary: only the 500 GB/day compliance logs stay 358 days in Frozen
    frozen_storage_gb = DAILY_LOGS_GB * FROZEN_DAYS  # 179,000 GB
    frozen_ram_exact = frozen_storage_gb / ELASTIC_FROZEN_RATIO  # 111.875 GB
    frozen_nodes = math.ceil(frozen_ram_exact / ELASTIC_NODE_RAM_GB)  # 2 nodes
    frozen_ram_rounded = frozen_nodes * ELASTIC_NODE_RAM_GB  # 128 GB

    # Production Full-Stack Supporting Nodes (12 instances = 152 GB RAM):
    # Masters 3x16=48, Kibana 2x8=16, Ingest 2x8=16, Coord 2x16=32, APM 2x16=32, Fleet 1x8=8
    supporting_prod_gb = 48 + 16 + 16 + 32 + 32 + 8  # 152 GB
    total_ram_prod = hot_ram_rounded + frozen_ram_rounded + supporting_prod_gb  # 728 GB
    eru_prod = math.ceil(total_ram_prod / ELASTIC_NODE_RAM_GB)  # 12 ERU
    annual_prod_usd = eru_prod * ELASTIC_ERU_PRICE_USD  # $168,000

    # Lean Supporting Alternative (Masters 3x16=48, Kibana 2x8=16, APM 1x8=8, Fleet 1x8=8 = 80 GB)
    supporting_lean_gb = 48 + 16 + 8 + 8  # 80 GB
    total_ram_lean = hot_ram_rounded + frozen_ram_rounded + supporting_lean_gb  # 656 GB
    eru_lean = math.ceil(total_ram_lean / ELASTIC_NODE_RAM_GB)  # 11 ERU
    annual_lean_usd = eru_lean * ELASTIC_ERU_PRICE_USD  # $154,000

    # Unrounded exact RAM check
    exact_total_ram = hot_ram_exact + frozen_ram_exact + supporting_prod_gb  # 664.275 GB
    eru_exact_ceil = math.ceil(exact_total_ram / ELASTIC_NODE_RAM_GB)  # 11 ERU

    assert hot_storage_gb == 12_012.0
    assert math.isclose(hot_ram_exact, 400.4)
    assert hot_nodes == 7 and hot_ram_rounded == 448.0
    assert frozen_storage_gb == 179_000.0
    assert math.isclose(frozen_ram_exact, 111.875)
    assert frozen_nodes == 2 and frozen_ram_rounded == 128.0
    assert supporting_prod_gb == 152
    assert total_ram_prod == 728.0 and eru_prod == 12 and annual_prod_usd == 168_000.0
    assert total_ram_lean == 656.0 and eru_lean == 11 and annual_lean_usd == 154_000.0
    assert eru_exact_ceil == 11

    return {
        "hot_storage_gb": hot_storage_gb,
        "hot_ram_exact": hot_ram_exact,
        "hot_nodes": hot_nodes,
        "hot_ram_rounded": hot_ram_rounded,
        "frozen_storage_gb": frozen_storage_gb,
        "frozen_ram_exact": frozen_ram_exact,
        "frozen_nodes": frozen_nodes,
        "frozen_ram_rounded": frozen_ram_rounded,
        "supporting_prod_gb": supporting_prod_gb,
        "total_ram_prod": total_ram_prod,
        "eru_prod": eru_prod,
        "annual_prod_usd": annual_prod_usd,
        "eru_lean": eru_lean,
        "annual_lean_usd": annual_lean_usd,
    }


def verify_datadog(indexed_pct: float, use_flex_358d: bool = False, infra_tier: str = "ent") -> dict:
    infra_rate = DD_INFRA_ENT_HOST_MO if infra_tier == "ent" else DD_INFRA_PRO_HOST_MO
    infra_annual = INFRA_HOSTS * infra_rate * MONTHS_PER_YEAR  # $16,560 (ent) or $10,800 (pro)
    apm_annual = APM_HOSTS * DD_APM_HOST_MO * MONTHS_PER_YEAR   # $14,880

    # Verify pooled APM span ingestion allowance covers 150 GB/day:
    apm_allowance_gb_mo = APM_HOSTS * 150.0  # 6,000 GB/mo
    actual_traces_gb_mo = DAILY_APM_METRICS_GB * DAYS_PER_YEAR / MONTHS_PER_YEAR  # 4,562.5 GB/mo
    apm_ingest_overage_gb_mo = max(0.0, actual_traces_gb_mo - apm_allowance_gb_mo)
    assert apm_ingest_overage_gb_mo == 0.0

    annual_logs_gb = DAILY_LOGS_GB * DAYS_PER_YEAR  # 182,500 GB/yr
    log_ingest_annual = annual_logs_gb * DD_LOG_INGEST_GB  # $18,250/yr

    # At 1 KB/event, 1 GB = 1M events -> 182,500M events/yr
    annual_events_m = annual_logs_gb * 1.0
    log_index_annual = (annual_events_m * indexed_pct) * DD_LOGS_7DAY_PER_M

    if use_flex_358d:
        flex_stored_m = DAILY_LOGS_GB * FROZEN_DAYS  # 179,000M stored events steady state
        cold_annual = flex_stored_m * DD_FLEX_STORED_PER_M_MO * MONTHS_PER_YEAR  # $107,400/yr
        archive_search_annual = 0.0
    else:
        cold_annual = 0.0  # S3 Archive forwarding is $0 Datadog license
        archive_search_annual = 1000.0 * MONTHS_PER_YEAR * DD_ARCHIVE_SEARCH_GB  # 1 TB/mo = $600/yr

    total_annual = infra_annual + apm_annual + log_ingest_annual + log_index_annual + cold_annual + archive_search_annual
    return {
        "infra_annual": infra_annual,
        "apm_annual": apm_annual,
        "log_ingest_annual": log_ingest_annual,
        "log_index_annual": log_index_annual,
        "cold_annual": cold_annual,
        "archive_search_annual": archive_search_annual,
        "total_annual": total_annual,
    }


if __name__ == "__main__":
    el = verify_elastic()
    dd_15 = verify_datadog(0.15)
    dd_20 = verify_datadog(0.20)
    dd_50 = verify_datadog(0.50)
    dd_naive = verify_datadog(1.00, use_flex_358d=True)

    assert round(dd_15["total_annual"]) == 85_056
    assert dd_20["total_annual"] == 96_645.0
    assert round(dd_50["total_annual"]) == 166_178
    assert dd_naive["total_annual"] == 388_865.0

    # 7-day targeted S3 Rehydration check (3,500 GB raw / 5x = 700 GB compressed; 80% unindexed rehydrated)
    rehyd_7d_scan = (500 * 7 / 5.0) * 0.10  # $70
    rehyd_7d_index = (500 * 7 * 0.80) * 1.27  # $3,556
    rehyd_7d_total = rehyd_7d_scan + rehyd_7d_index  # $3,626
    assert math.isclose(rehyd_7d_total, 3626.0)

    print("ALL FULL-STACK ASSERTIONS PASSED:")
    print(f"  Elastic Full-Stack Prod (12 ERUs / 21 nodes): ${el['annual_prod_usd']:,.0f}/yr")
    print(f"  Elastic Full-Stack Lean (11 ERUs / 15 nodes): ${el['annual_lean_usd']:,.0f}/yr")
    print(f"  Datadog 15% Indexed + S3 Archive (Ent Infra): ${dd_15['total_annual']:,.2f}/yr")
    print(f"  Datadog 20% Indexed + S3 Archive (Ent Infra): ${dd_20['total_annual']:,.2f}/yr")
    print(f"  Datadog 50% Indexed + S3 Archive (Parity):    ${dd_50['total_annual']:,.2f}/yr")
    print(f"  Datadog 100% 7d Std + 358d Flex (Naive):      ${dd_naive['total_annual']:,.2f}/yr")
    print(f"  7-Day Full-Stream S3 Rehydration Event:       ${rehyd_7d_total:,.2f}")
