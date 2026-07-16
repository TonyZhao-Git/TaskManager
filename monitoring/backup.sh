#!/bin/bash
# ============================================
# TaskManager 监控数据备份脚本
# 备份 Prometheus 时序数据、Grafana 配置和告警规则
# 建议通过 crontab 定期执行，如每天凌晨 2 点
# 0 2 * * * /home/taskmanager/monitoring/backup.sh >> /var/log/taskmanager-backup.log 2>&1
# ============================================

set -e

BACKUP_DIR="/home/taskmanager/backups/monitoring"
BACKUP_RETENTION_DAYS=30
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_FILE="/var/log/taskmanager-backup.log"

PROMETHEUS_CONFIG_DIR="/usr/local/prometheus/prometheus-3.5.1.linux-amd64"
PROMETHEUS_DATA_DIR="/var/lib/prometheus/data"
GRAFANA_CONFIG_DIR="/etc/grafana"
GRAFANA_DATA_DIR="/var/lib/grafana"
ALERTMANAGER_CONFIG_DIR="/usr/local/alertmanager"

mkdir -p "$BACKUP_DIR"
mkdir -p "$(dirname "$LOG_FILE")"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

log "开始监控数据备份..."

# 1. 备份 Prometheus 配置和规则
log "备份 Prometheus 配置..."
if [ -d "$PROMETHEUS_CONFIG_DIR" ]; then
    tar -czf "$BACKUP_DIR/prometheus_config_${TIMESTAMP}.tar.gz" \
        -C /usr/local/prometheus/prometheus-3.5.1.linux-amd64 prometheus.yml rules/ 2>/dev/null
    log "  Prometheus 配置文件备份完成"
else
    log "  Prometheus 配置目录不存在，跳过"
fi

# 2. 创建 Prometheus 时序数据快照
log "创建 Prometheus 数据快照..."
SNAPSHOT_RESPONSE=$(curl -s -XPOST http://localhost:9090/api/v1/admin/tsdb/snapshot 2>/dev/null)
if echo "$SNAPSHOT_RESPONSE" | grep -q '"status":"success"'; then
    SNAPSHOT_NAME=$(echo "$SNAPSHOT_RESPONSE" | grep -o '"name":"[^"]*"' | cut -d'"' -f4)
    if [ -n "$SNAPSHOT_NAME" ] && [ -d "$PROMETHEUS_DATA_DIR/snapshots/$SNAPSHOT_NAME" ]; then
        tar -czf "$BACKUP_DIR/prometheus_snapshot_${TIMESTAMP}.tar.gz" \
            -C "$PROMETHEUS_DATA_DIR/snapshots" "$SNAPSHOT_NAME"
        log "  Prometheus 快照备份完成: $SNAPSHOT_NAME"
        rm -rf "$PROMETHEUS_DATA_DIR/snapshots/$SNAPSHOT_NAME"
    fi
else
    log "  Prometheus 快照创建失败，需在启动参数中添加 --web.enable-admin-api"
fi

# 3. 备份 Grafana 配置和数据
log "备份 Grafana 数据..."
if [ -d "$GRAFANA_CONFIG_DIR" ]; then
    tar -czf "$BACKUP_DIR/grafana_config_${TIMESTAMP}.tar.gz" \
        -C /etc grafana/ 2>/dev/null
    log "  Grafana 配置文件备份完成"
fi

if [ -f "$GRAFANA_DATA_DIR/grafana.db" ]; then
    cp "$GRAFANA_DATA_DIR/grafana.db" "$BACKUP_DIR/grafana_db_${TIMESTAMP}.db"
    log "  Grafana 数据库备份完成"
fi

# 4. 通过 Grafana API 导出所有仪表盘
log "导出 Grafana 仪表盘..."
if command -v jq &> /dev/null; then
    GRAFANA_URL="http://localhost:3000"
    GRAFANA_USER="${GRAFANA_USER:-admin}"
    GRAFANA_PASSWORD="${GRAFANA_PASSWORD:-admin}"

    DASHBOARDS=$(curl -s -u "$GRAFANA_USER:$GRAFANA_PASSWORD" \
        "$GRAFANA_URL/api/search?type=dash-db" 2>/dev/null | jq -r '.[].uid' 2>/dev/null)

    if [ -n "$DASHBOARDS" ]; then
        for uid in $DASHBOARDS; do
            curl -s -u "$GRAFANA_USER:$GRAFANA_PASSWORD" \
                "$GRAFANA_URL/api/dashboards/uid/$uid" \
                -o "$BACKUP_DIR/dashboard_${uid}_${TIMESTAMP}.json" 2>/dev/null
        done
        log "  Grafana 仪表盘导出完成 ($(echo "$DASHBOARDS" | wc -l) 个)"
    else
        log "  未找到仪表盘或导出失败"
    fi
else
    log "  jq 未安装，跳过 Grafana API 备份"
fi

# 5. 备份 Alertmanager 配置
log "备份 Alertmanager 配置..."
if [ -d "$ALERTMANAGER_CONFIG_DIR" ]; then
    tar -czf "$BACKUP_DIR/alertmanager_config_${TIMESTAMP}.tar.gz" \
        -C /etc alertmanager/alertmanager.yml alertmanager/templates/ 2>/dev/null
    log "  Alertmanager 配置文件备份完成"
fi

# 6. 清理过期备份
log "清理 ${BACKUP_RETENTION_DAYS} 天前的备份..."
find "$BACKUP_DIR" -type f \( -name "*.tar.gz" -o -name "*.db" -o -name "*.json" \) \
    -mtime +$BACKUP_RETENTION_DAYS -delete 2>/dev/null

# 7. 汇总
BACKUP_SIZE=$(du -sh "$BACKUP_DIR" 2>/dev/null | cut -f1)
log "备份完成！备份目录: $BACKUP_DIR, 总大小: ${BACKUP_SIZE:-未知}"
log "============================================"