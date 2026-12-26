# Examples

- **[web-page.html](web-page.html):** the font on plain text, on a dark background and in a typing box. Download the repo and open it in a browser.
- **[fix.js](fix.js):** corrects text from the command line with the same rules.
  ```sh
  node examples/fix.js < examples/letter.txt
  ```

`letter.txt` before and after:

| Before | After |
|---|---|
| سلام، دیروز نامه ات رسید. کتاب ها را روی میز گزاشتم. | سلام، دیروز نامه ات رسید. کتاب‌ها را روی میز گذاشتم. |
| خاهر من می خواست بیاید ولی حاظر نبود. لسه ام هم درد می کند. | خواهر من می‌خواست بیاید ولی حاضر نبود. لثه ام هم درد می‌کند. |
| لطفا ادرس مدرسه را بفرست. | لطفا آدرس مدرسه را بفرست. |

«نامه ات» stays as it is: that half-space is one of the mistakes the font does not know.
