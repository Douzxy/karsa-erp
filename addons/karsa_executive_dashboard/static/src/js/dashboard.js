/** @odoo-module **/

import { Component, onMounted, onWillStart, onWillUnmount, useRef, useState } from "@odoo/owl";
import { loadBundle } from "@web/core/assets";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class KarsaExecutiveDashboard extends Component {
    static template = "karsa_executive_dashboard.Main";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.channelChartRef = useRef("channelChart");
        this.expiryChartRef = useRef("expiryChart");
        this.charts = {};
        this.state = useState({
            loading: true,
            data: {
                company_name: "PT Karsa Niaga Nusantara",
                currency_symbol: "Rp",
                kpis: {},
                charts: {
                    revenue_by_channel: { labels: [], confirmed: [], pending: [] },
                    batch_health: { labels: [], values: [] },
                },
                recent_orders: [],
                expiry_watchlist: [],
                recent_logs: [],
            },
        });

        onWillStart(async () => {
            await Promise.all([
                loadBundle("web.chartjs_lib"),
                this.loadData(false),
            ]);
        });

        onMounted(() => {
            this.renderCharts();
        });

        onWillUnmount(() => {
            this.destroyCharts();
        });
    }

    async loadData(shouldRender = true) {
        this.state.loading = true;
        try {
            const result = await this.orm.call(
                "karsa.dashboard.service",
                "get_dashboard_data",
                []
            );
            this.state.data = result;
        } finally {
            this.state.loading = false;
        }
        if (shouldRender) {
            this.renderCharts();
        }
    }

    destroyCharts() {
        Object.values(this.charts).forEach((chart) => {
            if (chart) {
                chart.destroy();
            }
        });
        this.charts = {};
    }

    renderCharts() {
        if (typeof window.Chart === "undefined") {
            return;
        }
        this.destroyCharts();

        const chartsData = this.state.data.charts || {};
        const revData = chartsData.revenue_by_channel || { labels: [], confirmed: [], pending: [] };
        const batchData = chartsData.batch_health || { labels: [], values: [] };

        if (this.channelChartRef.el) {
            this.charts.channel = new window.Chart(this.channelChartRef.el, {
                type: "bar",
                data: {
                    labels: revData.labels,
                    datasets: [
                        {
                            label: "Confirmed Revenue",
                            data: revData.confirmed,
                            backgroundColor: "#714B67",
                            borderRadius: 4,
                        },
                        {
                            label: "Awaiting Approval / Quote",
                            data: revData.pending,
                            backgroundColor: "#017E84",
                            borderRadius: 4,
                        },
                    ],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: "bottom" },
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                callback: (val) =>
                                    "Rp " + (Number(val) / 1000000).toFixed(0) + "M",
                            },
                        },
                    },
                },
            });
        }

        if (this.expiryChartRef.el) {
            this.charts.expiry = new window.Chart(this.expiryChartRef.el, {
                type: "doughnut",
                data: {
                    labels: batchData.labels,
                    datasets: [
                        {
                            data: batchData.values,
                            backgroundColor: ["#198754", "#f0ad4e", "#dc3545"],
                            borderWidth: 2,
                        },
                    ],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: "62%",
                    plugins: {
                        legend: { position: "bottom" },
                    },
                },
            });
        }
    }

    formatMoney(amount) {
        const val = Number(amount || 0);
        return (
            (this.state.data.currency_symbol || "Rp") +
            " " +
            val.toLocaleString("id-ID", { maximumFractionDigits: 0 })
        );
    }

    openList(resModel, name, domain = []) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: name,
            res_model: resModel,
            views: [
                [false, "list"],
                [false, "form"],
            ],
            domain: domain,
        });
    }

    openRecord(resModel, resId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: resModel,
            res_id: resId,
            views: [[false, "form"]],
            target: "current",
        });
    }
}

registry
    .category("actions")
    .add("karsa_executive_dashboard.main", KarsaExecutiveDashboard);
