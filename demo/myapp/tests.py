from django.test import TestCase
from django.urls import reverse

from .models import Review

# Create your tests here.

class ReviewCRUDTests(TestCase):
    """Lab 10: create, read, update and delete reviews."""

    def setUp(self):
        self.review = Review.objects.create(
            email="student@e-uvt.ro", rating=4, comment="Site foarte util!"
        )

    # ---------- Read ----------
    def test_home_lists_reviews_newest_first(self):
        Review.objects.create(email="nou@e-uvt.ro", rating=5, comment="Cea mai noua")
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        emails = [r.email for r in response.context['reviews']]
        self.assertEqual(emails, ["nou@e-uvt.ro", "student@e-uvt.ro"])
        self.assertContains(response, reverse('update_review', args=[self.review.id]))
        self.assertContains(response, reverse('delete_review', args=[self.review.id]))
        self.assertContains(response, reverse('submit_review'))

    def test_home_without_reviews(self):
        Review.objects.all().delete()
        response = self.client.get(reverse('home'))
        self.assertContains(response, "No reviews yet")

    # ---------- Create ----------
    def test_submit_form_is_displayed(self):
        response = self.client.get(reverse('submit_review'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="email"')
        self.assertContains(response, 'name="rating"')
        self.assertContains(response, 'name="comment"')
        self.assertContains(response, 'csrfmiddlewaretoken')

    def test_submit_valid_review_saves_and_redirects(self):
        response = self.client.post(reverse('submit_review'), {
            'email': 'altul@e-uvt.ro', 'rating': 5, 'comment': 'Excelent!'
        })
        self.assertRedirects(response, reverse('home'))
        self.assertTrue(Review.objects.filter(email='altul@e-uvt.ro', rating=5).exists())

    def test_submit_invalid_review_shows_errors(self):
        response = self.client.post(reverse('submit_review'), {
            'email': 'not-an-email', 'rating': 9, 'comment': ''
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Review.objects.count(), 1)
        form = response.context['form']
        self.assertIn('email', form.errors)
        self.assertIn('rating', form.errors)
        self.assertIn('comment', form.errors)

    def test_submit_requires_csrf_token(self):
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        response = client.post(reverse('submit_review'), {
            'email': 'a@b.ro', 'rating': 3, 'comment': 'x'
        })
        self.assertEqual(response.status_code, 403)

    # ---------- Update ----------
    def test_update_form_is_prefilled(self):
        response = self.client.get(reverse('update_review', args=[self.review.id]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['form'].instance, self.review)
        self.assertContains(response, 'value="student@e-uvt.ro"')
        self.assertContains(response, 'Site foarte util!')

    def test_update_review_changes_data(self):
        response = self.client.post(reverse('update_review', args=[self.review.id]), {
            'email': 'student@e-uvt.ro', 'rating': 2, 'comment': 'Actualizat'
        })
        self.assertRedirects(response, reverse('home'))
        self.review.refresh_from_db()
        self.assertEqual(self.review.rating, 2)
        self.assertEqual(self.review.comment, 'Actualizat')
        self.assertEqual(Review.objects.count(), 1)

    def test_model_update_review_method(self):
        self.review.update_review('nou@e-uvt.ro', 1, 'Prin metoda modelului')
        self.review.refresh_from_db()
        self.assertEqual(
            (self.review.email, self.review.rating, self.review.comment),
            ('nou@e-uvt.ro', 1, 'Prin metoda modelului'),
        )

    def test_update_missing_review_returns_404(self):
        response = self.client.get(reverse('update_review', args=[9999]))
        self.assertEqual(response.status_code, 404)

    # ---------- Delete ----------
    def test_delete_get_shows_confirmation_and_keeps_review(self):
        response = self.client.get(reverse('delete_review', args=[self.review.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Are you sure you want to delete the review by student@e-uvt.ro?')
        self.assertTrue(Review.objects.filter(pk=self.review.id).exists())

    def test_delete_post_removes_review(self):
        response = self.client.post(reverse('delete_review', args=[self.review.id]))
        self.assertRedirects(response, reverse('home'))
        self.assertFalse(Review.objects.filter(pk=self.review.id).exists())

    def test_delete_missing_review_returns_404(self):
        response = self.client.post(reverse('delete_review', args=[9999]))
        self.assertEqual(response.status_code, 404)
