import { Page } from '@playwright/test';

export class ArticlePage {
  private readonly deleteButton = this.page.getByRole('buton', { name: /Delete Article/i }).first();

  constructor(private readonly page: Page) {}

  async deleteArticle(): Promise<void> {
    await this.deleteButton.click();
  }
}
