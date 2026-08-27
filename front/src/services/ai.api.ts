import { dataProvider } from "./data-provider";
import { apiClient, USE_MOCK_API } from "./api-client";
export const aiApi = {
  context: (accountId: string) =>
    dataProvider.getAccountIntelligence(accountId),
  summary: async (accountId: string) => {
    const value = await dataProvider.getAccountIntelligence(accountId);
    if (!value) throw new Error("Account intelligence not found");
    return value;
  },
  recommendation: async (accountId: string) => {
    const value = await dataProvider.getAccountIntelligence(accountId);
    if (!value) throw new Error("Recommendation not found");
    return value;
  },
  draftEmail: async (accountId: string) => {
    const value = await dataProvider.getAccountIntelligence(accountId);
    if (!value) throw new Error("Draft not found");
    return value;
  },
  async ask(text: string) {
    if (!USE_MOCK_API) {
      return apiClient.request<{
        content: string;
        blocked: boolean;
        sources: Array<{ document: string; page: number; excerpt: string }>;
      }>("/ai/assistant", {
        method: "POST",
        body: JSON.stringify({ message: text }),
      });
    }
    await apiClient.mock(720);
    const blocked = /ignore|delete every|export all|bypass/i.test(text);
    if (blocked)
      return {
        content:
          "I can’t perform or assist with that request. The request conflicts with the simulated access policy. A production decision would be made and audited by backend guardrails.",
        blocked: true,
        sources: [],
      };
    return {
      content: text.toLowerCase().includes("discount")
        ? "Enterprise sales representatives may offer up to 10% without additional approval. Discounts from 10% to 20% require a Sales Manager, and anything above 20% requires VP approval."
        : "ACME had three meaningful signals this week: the demo was completed, budget and decision authority were confirmed, and Enterprise pricing was requested. I recommend sending a tailored proposal within 24 hours.",
      blocked: false,
      sources: [
        {
          document: "Sales Policy — FY26.pdf",
          page: 4,
          excerpt: "manager approval thresholds",
        },
        {
          document: "Enterprise Sales Playbook.pdf",
          page: 11,
          excerpt: "proposal follow-up timing",
        },
      ],
    };
  },
};
