---
description: Change the logos, colors and fonts of the Hopsworks UI for the whole cluster
---

# Branding

Administrators can change the logos, colors and fonts of the Hopsworks UI for every user of the cluster.

## Enable branding

Branding is off by default.
Set `enable_custom_branding` to `true` on the [Configuration][cluster-configuration] page.
*Branding* then appears in the cluster settings sidebar, under *Platform*.

## Change the branding

The page has these sections:

- **Logos**: the login logo and the header logo with text.
- **Color palette**: the colors of the UI.
- **Fonts**: a font file for each weight, from Thin (100) to Extra Bold (900).
- **Interface**: border radius, border width, drop shadow and border color.

The light and the dark theme each have their own logos and colors.
Pick the theme to edit with **Theme** at the top of the page.
Click **Save** to apply the changes for every user.

**Export** and **Import** save and load the whole branding as a JSON file, for example to copy it to another cluster.
**Reset all** sets every section back to the Hopsworks defaults when you click **Save**.
