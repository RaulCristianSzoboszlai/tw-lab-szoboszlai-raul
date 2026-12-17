import datetime
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Review, Post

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


TEST_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class PostTests(TestCase):
    """Lab 11: posts stored in the database, listed on home, each with its own page."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    @staticmethod
    def make_image(name='test.gif'):
        # Smallest valid GIF (1x1 pixel), accepted by ImageField / Pillow
        gif = (b'GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04'
               b'\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;')
        return SimpleUploadedFile(name, gif, content_type='image/gif')

    def setUp(self):
        self.post = Post.objects.create(
            title='Primul post', post_date=datetime.date(2026, 12, 17),
            image=self.make_image(), paragraph='Rezumat scurt',
            more_details_for_the_dedicated_page='Detalii doar pe pagina dedicata',
        )

    def test_home_lists_posts_with_detail_link(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.post, response.context['posts'])
        self.assertContains(response, 'Primul post')
        self.assertContains(response, 'Rezumat scurt')
        self.assertContains(response, self.post.image.url)
        self.assertContains(response, reverse('post_detail', args=[self.post.id]))
        self.assertNotContains(response, 'Detalii doar pe pagina dedicata')

    def test_post_detail_page(self):
        response = self.client.get(reverse('post_detail', args=[self.post.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, './html/post_detail.html')
        self.assertContains(response, '<title>Primul post</title>', html=True)
        self.assertContains(response, 'Rezumat scurt')
        self.assertContains(response, 'Detalii doar pe pagina dedicata')
        self.assertContains(response, self.post.image.url)

    def test_post_detail_missing_returns_404(self):
        response = self.client.get(reverse('post_detail', args=[9999]))
        self.assertEqual(response.status_code, 404)

    def test_more_details_default(self):
        post = Post.objects.create(title='Fara detalii', post_date=datetime.date.today(),
                                   image=self.make_image(), paragraph='p')
        self.assertEqual(post.more_details_for_the_dedicated_page, ' ')

    def test_admin_crud_for_posts(self):
        User.objects.create_superuser('admin', 'admin@example.com', 'parola-test-123')
        self.client.login(username='admin', password='parola-test-123')

        # Create
        response = self.client.post(reverse('admin:myapp_post_add'), {
            'title': 'Post din admin', 'post_date': '2026-12-17',
            'image': self.make_image('admin.gif'), 'paragraph': 'Adaugat din admin',
            'more_details_for_the_dedicated_page': 'Mai multe',
        })
        self.assertRedirects(response, reverse('admin:myapp_post_changelist'))
        created = Post.objects.get(title='Post din admin')
        self.assertContains(self.client.get(reverse('home')), 'Post din admin')

        # Read
        response = self.client.get(reverse('admin:myapp_post_changelist'))
        self.assertContains(response, 'Post din admin')

        # Update
        response = self.client.post(reverse('admin:myapp_post_change', args=[created.id]), {
            'title': 'Post modificat', 'post_date': '2026-12-18',
            'paragraph': 'Adaugat din admin', 'more_details_for_the_dedicated_page': 'Mai multe',
        })
        self.assertRedirects(response, reverse('admin:myapp_post_changelist'))
        created.refresh_from_db()
        self.assertEqual(created.title, 'Post modificat')

        # Delete
        response = self.client.post(reverse('admin:myapp_post_delete', args=[created.id]), {'post': 'yes'})
        self.assertRedirects(response, reverse('admin:myapp_post_changelist'))
        self.assertFalse(Post.objects.filter(pk=created.id).exists())
