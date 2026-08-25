import { dataProvider } from "./data-provider";
export const approvalsApi = {
  list: () => dataProvider.getApprovals(),
  resolve: (id: string, status: "APPROVED" | "REJECTED", reason?: string) =>
    dataProvider.resolveApproval(id, status, reason),
};
