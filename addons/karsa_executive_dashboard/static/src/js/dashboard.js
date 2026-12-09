/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class KarsaExecutiveDashboard extends Component {
    static template = "karsa_executive_dashboard.Main";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            loading: true,
            data: {
                company_name: "PT Karsa Niaga Nusantara",
                currency_symbol: "Rp",
                kpis: {},
                recent_orders: [],
                expiry_watchlist: [],
                recent_logs: [],
            },
        });

        onWillStart(async () => {
            await this.loadData();
        });
    }

    async loadData() {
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
