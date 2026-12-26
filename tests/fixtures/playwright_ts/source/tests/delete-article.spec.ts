import { test, expect } from '@playwright/test';
import { ArticlePage } from '../pages/ArticlePage';

test.describe('Delete Article', () => {
  test('user can delete their own article @positive', async ({ page }) => {
    const articlePage = new ArticlePage(page);
    await page.goto('/article/some-slug');
    await articlePage.deleteArticle();
    await expect(page).toHaveURL('/');
  });

  test('opening a deleted article does not crash @negative', async ({ page }) => {
    await page.goto('/article/gone');
    await expect(page.locator('body')).toBeVisible();
  });
});
