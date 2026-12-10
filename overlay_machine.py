
    def rnd_gen(self):
        self._clear_categories()

        if self.user_path:
            # Если загружена картинка, обязательно используем её.
            # Дополнительно случайно выбираем 0–2 других эффекта.
            available = list(range(min(19, len(CATEGORIES))))
            count = random.randint(0, 2)

            selected = random.sample(
                available,
                min(count, len(available))
            )
            selected.append(19)

        else:
            # Если картинки нет — обычный случайный микс.
            available = list(range(min(19, len(CATEGORIES))))
            count = random.randint(1, 3)
            selected = random.sample(available, count)

        for category in selected:
            self._select_category(category)

        for i in range(3):
            rgb = (
                random.randint(25, 255),
                random.randint(25, 255),
                random.randint(25, 255)
            )
            self.colors[i] = rgb
            self.col_btns[i].configure(
                bg=_hex(rgb),
                fg="black" if sum(rgb) > 380 else "white"
            )

        self.seed = random.randint(1, 999999)

        if self.mode_var.get() == "anim":
            self.gen_anim()
        else:
            self._render_static(False)
