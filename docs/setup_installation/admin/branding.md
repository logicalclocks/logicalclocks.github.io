---
description: Change the name, logos, colors and fonts of the Hopsworks UI for the whole cluster
---

# Branding

Administrators can change the name, logos, colors and fonts of the Hopsworks UI for every user of the cluster.

## Enable branding

Branding is off by default.
Set `enable_custom_branding` to `true` on the [Configuration][cluster-configuration] page.
*Branding* then appears in the cluster settings sidebar, under *Platform*.

## Change the branding

The page has these cards:

- **Product name and favicon**: the name replaces "Hopsworks" in page titles, sign-in pages, menus and account emails, and the favicon is the icon in the browser tab.
- **Color Palettes**: the colors of the UI.
- **Interface**: border radius, border width, drop shadow and border color.
- **Logo**: the login logo, shown on every sign-in page, and the header logo with text.
- **Fonts**: a font file for each weight, from Thin (100) to Extra Bold (900).

The light and the dark theme each have their own logos and colors.
Pick the theme to edit with **Theme** at the top of the page.
Click **Save Branding Settings** to apply the changes for every user.

**Export** and **Import** save and load the whole branding as a JSON file, for example to copy it to another cluster.
**Reset all** sets every card back to the Hopsworks defaults when you click **Save Branding Settings**.
