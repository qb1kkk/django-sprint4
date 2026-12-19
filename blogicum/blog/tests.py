from datetime import timedelta
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import Category, Comment, Post, User


@override_settings(DEBUG=False)
class BlogChecks(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            'test.name+1', 'reader@example.org', 'Demo-user-7129'
        )
        cls.other = User.objects.create_user('reader')
        cls.cat = Category.objects.create(title='Мир', slug='world')
        cls.post = Post.objects.create(
            author=cls.owner, title='Заметка', text='Описание',
            category=cls.cat, pub_date=timezone.now(),
        )
        cls.detail = reverse('blog:post_detail', args=[cls.post.pk])
        cls.profile = reverse('blog:profile', args=[cls.owner.username])

    def test_schedule(self):
        self.post.pub_date += timedelta(days=1)
        self.post.save()
        self.assertEqual(self.client.get(self.detail).status_code, 404)
        self.assertNotContains(self.client.get(self.profile), self.post.title)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(self.detail), self.post.title)
        self.assertContains(self.client.get(self.profile), self.post.title)

    def test_unpublished_category(self):
        self.cat.is_published = False
        self.cat.save()
        self.assertEqual(self.client.get(self.detail).status_code, 404)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(self.detail), self.post.title)

    def test_removed_category(self):
        self.cat.delete()
        self.post.refresh_from_db()
        self.assertIsNone(self.post.category)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(self.profile), self.post.title)
        self.assertContains(self.client.get(self.detail), self.post.title)

    def test_post_permissions(self):
        self.client.force_login(self.other)
        for route in ('blog:edit_post', 'blog:delete_post'):
            url = reverse(route, args=[self.post.pk])
            self.assertRedirects(self.client.post(url), self.detail)
        self.post.refresh_from_db()

    def test_comment_pair(self):
        self.client.force_login(self.owner)
        comment = Comment.objects.create(
            post=self.post, author=self.owner, text='Мнение'
        )
        url = reverse('blog:delete_comment', args=[999, comment.pk])
        self.assertEqual(self.client.post(url).status_code, 404)
        comment.refresh_from_db()

    def test_upload(self):
        self.client.force_login(self.owner)
        data = BytesIO()
        Image.new('RGB', (4, 4)).save(data, 'PNG')
        with TemporaryDirectory() as folder, self.settings(MEDIA_ROOT=folder):
            result = self.client.post(reverse('blog:create_post'), {
                'title': 'Снимок', 'text': 'Фото', 'category': self.cat.pk,
                'is_published': 'on', 'pub_date': '2021-01-20T14:00',
                'image': SimpleUploadedFile('img.png', data.getvalue()),
            })
            self.assertRedirects(result, self.profile)
            post = Post.objects.get(title='Снимок')
            self.assertTrue(Path(post.image.path).exists())
            for url in (self.profile, reverse('blog:index'),
                        reverse('blog:category_posts', args=[self.cat.slug]),
                        reverse('blog:post_detail', args=[post.pk])):
                self.assertContains(self.client.get(url), post.image.url)

    def test_email_file(self):
        backend = 'django.core.mail.backends.filebased.EmailBackend'
        with TemporaryDirectory() as folder, self.settings(
            EMAIL_BACKEND=backend, EMAIL_FILE_PATH=folder
        ):
            self.client.post(reverse('password_reset'),
                             {'email': self.owner.email})
            self.assertEqual(len(list(Path(folder).glob('*.log'))), 1)

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(reverse('login'))
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, 'pages/403csrf.html')
