import { dataProvider } from "./data-provider";
export const auditApi = { list: () => dataProvider.getAuditEvents() };
