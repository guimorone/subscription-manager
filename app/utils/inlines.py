from unfold.admin import StackedInline, TabularInline


class BaseTabularInline(TabularInline):
    tab = True
    can_delete = True
    extra = 0


class BaseStackedInline(StackedInline):
    tab = True
    can_delete = True
    extra = 0
