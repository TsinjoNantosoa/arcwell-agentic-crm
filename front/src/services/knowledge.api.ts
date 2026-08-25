import { dataProvider } from "./data-provider";
export const knowledgeApi = {
  list: () => dataProvider.getKnowledgeDocuments(),
  upload: (file: File) => dataProvider.uploadDocument(file),
};
