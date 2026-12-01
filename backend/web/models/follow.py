from django.core.exceptions import ValidationError
from django.db import models
from django.utils.timezone import now

from web.models.user import UserProfile


class UserFollow(models.Model):
    """用户之间的关注关系（follower 关注 following）。"""

    follower = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='following_relations',
    )
    following = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='follower_relations',
    )
    create_time = models.DateTimeField(default=now, db_index=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['follower', 'following'],
                name='unique_user_follow',
            ),
        ]
        ordering = ['-create_time', '-id']

    def clean(self):
        if self.follower_id and self.follower_id == self.following_id:
            raise ValidationError('不能关注自己')

    def __str__(self):
        return f'{self.follower.user.username} -> {self.following.user.username}'
