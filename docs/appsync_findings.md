# Reading a saved CartoScope Bookmark without a browser

CartoScope keeps a saved Bookmark in its AppSync GraphQL API. One `getBookmark(id)` query returns the whole
Bookmark: the Dataset it shows, the view, the layers and every ROI with its geometry. `cartoagent_lite/appsync.py`
sends that query with no browser and writes the ROIs as GeoJSON:

```
python3 cartoagent_lite/appsync.py <bookmark-id> -o rois.geojson
```

The Bookmark id is the `bookmark=` value of a share link (`<site>/dataset?bookmark=<id>`). Bookmark ids do not
expire. The measurements below were made on `test.cartoscope.app` in August 2026.

## Configuration: nothing is stored in this repository

The read needs two values: the AppSync endpoint and the Cognito identity pool id that CartoScope uses. Any
CartoScope visitor can see both, but they identify CartoScope's own cloud deployment, so this repository never
holds them, nor any key or token. Give them as environment variables:

| Variable | Value |
|---|---|
| `CARTOAGENT_LITE_APPSYNC_ENDPOINT` | `https://<appsync-api-id>.appsync-api.<region>.amazonaws.com/graphql` |
| `CARTOAGENT_LITE_COGNITO_IDENTITY_POOL` | `<region>:<uuid>` |

or in an untracked `local/appsync.json` as `{"endpoint": …, "identity_pool_id": …}`. Without them the module
stops and says which value is missing.

## How the read signs in

The read uses the anonymous role that every CartoScope page visitor gets; no one logs in. Two unsigned calls to
Cognito Identity (`GetId`, then `GetCredentialsForIdentity`) return short-lived credentials, and the GraphQL
request is signed with them (AWS Signature Version 4). The module does this with the Python standard library only
(`urllib`, `hmac`, `hashlib`). The signing region is read from the endpoint host; the Cognito region is the prefix
of the pool id. The two need not be the same.

## The query

The module asks only for what the conversion uses. It asks for no owner or author field.

```graphql
query ($id: ID!) { getBookmark(id: $id) {
  id scope dataset { catalogId provider yaml bucket uri }
  title description
  viewState { lat lng zoom isFactorDrawerOpen }
  assets { title assetType factorId options toggledOptions assetUrls
           properties { id color { r g b a } alias topN }
           styles { color radius opacity visibility }
           interactionMode factorToggleStates alias_source hasK2 }
  createdAt updatedAt } }
```

## Where the ROIs are

The ROI geometries come inside this one response; loading a Bookmark in the browser fetches no other ROI file.
A Bookmark's `assets` hold the whole session. One Bookmark of 582 ROIs had 589 assets: 582 `roi`, 4 `bg`
(background images), 1 `factor`, 1 `orientation` and 1 `bookmark_metadata`. Factor assets carry the label aliases
(`properties.alias` and `alias_source`), so a Bookmark save is what keeps uploaded aliases.

An ROI asset looks like this:

```jsonc
{ "title": "ROI311", "assetType": "roi",
  "options": "{\"color\":\"#4488ff\",\"expectedLoadingOption\":\"all\",
               \"status\":\"Loading\",\"geometry\":{…}}",   // a JSON *string*
  "toggledOptions": "{}", "assetUrls": "{}",
  "styles": {"color":"#4488ff","radius":2.2,"opacity":0.8,"visibility":true} }
```

`options` is a JSON string, and its `geometry` is already a GeoJSON `Feature` holding a `MultiPolygon` (582 of 582
measured). So the conversion passes the geometry through and only names it: `properties.title` (and `name`, the
same value) is the asset title, `color` the asset colour. CartoScope names drawn ROIs `ROI<n>` itself (as
`ROI311` above), so an ROI with no title is named `ROI_untitled_<n>`, which cannot collide with a real ROI.

## Checks

- **Same geometry as the browser.** For one Bookmark of 582 ROIs the headless read gave the same 582 ROIs, the
  same 5,682 vertices in the same order and the same coordinates to the last digit as the save request the
  CartoScope page itself sent.
- **Wrong id.** An unknown or malformed id returns `getBookmark: null` with no GraphQL error; the module stops
  with an error instead of returning an empty result. A GraphQL `errors` array stops it the same way. A bad
  signature gives HTTP 400.
- **Lost geometry is an error.** If a Bookmark has ROI assets but fewer of them (or none) carry usable geometry,
  the command exits **2**, prints kept and expected counts, and writes nothing. That means CartoScope changed its
  asset format; do not use the short output. Exit codes: **0** written, **2** partial or empty, **1** error.
- **Duplicate titles.** Same-named ROIs are reported on stderr: tools that sum counts by title would merge them.
- The signing code is checked offline against AWS's own published key-derivation example
  (`tests/test_appsync.py`).

## Saving a Bookmark

Saving, renaming and deleting a Bookmark need a CartoScope user who is signed in. This module does not do them,
on purpose: Bookmark saves stay in the user's browser, approved one at a time. Two facts help there:

- Renaming a Bookmark or changing its description does not change its view or its ROIs. There is no way to add
  ROIs to a saved Bookmark: new ROIs mean a new Bookmark.
- An ROI upload lives only in the open page until a Bookmark is saved. Reloading the page drops uploaded ROIs
  that were not saved.

## How many ROIs fit in one Bookmark

A save of 582 ROIs (a 483,567-byte request, about 830 bytes per ROI) worked. A save of about 2 MB of ROI geometry
failed with CartoScope's storage error:

```
DynamoDB:DynamoDbException — Item size has exceeded the maximum allowed size
```

The exact limit lies between the two and was not measured. Split ROI sets of more than about 600 ROIs over
several Bookmarks; treat 600 as a safe starting point, not a measured limit.

## Status

The read works and is checked, but it is not offered as a routine tool: the CartoScope maintainers have not yet
agreed to it (item 4 of the rules in `appsync_graphql.md`). The browser route (`js/cartoscope_fiber.js`
`findShapeArray`) reads the ROIs of an open page, including ROIs that were never saved in a Bookmark.
