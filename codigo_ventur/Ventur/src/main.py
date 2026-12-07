import flet as ft

from controllers.app_controller import AppController


def main(page: ft.Page):
    AppController(page)


ft.run(main)
