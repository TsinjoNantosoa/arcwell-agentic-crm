import { dataProvider } from "./data-provider";
export const dashboardApi = {
  summary: () => dataProvider.getDashboardSummary(),
};
