// Tokyu 5000 LED overlay. Requires ANTE 1.1.0 train scripting.
// Original body model: NonPlayerCharacter. This overlay does not replace it.
include(Resources.id("mtrsteamloco:scripts/display_helper.js"));
include(Resources.id("tokyu:scripts/led_geometry.js"));
include(Resources.id("tokyu:scripts/minecraft_font.js"));

var TOKYU_CYCLE_MS = 4000;
var TOKYU_COLOR = new java.awt.Color(0xFF9900);

function destinationLanguages(train) {
    if (!train.isOnRoute()) return ["回送"];
    var platforms = train.getThisRoutePlatforms();
    if (platforms == null || platforms.size() === 0) return ["回送"];
    var index = train.getThisRoutePlatformsNextIndex();
    // ANTE can return size() at the last platform; the last entry still
    // contains the current route's destination, not the following route's.
    index = Math.max(0, Math.min(index, platforms.size() - 1));
    var value = platforms.get(index).destinationName;
    if (value == null) return ["回送"];
    var segments = String(value).split("||")[0].split("|");
    var result = [];
    for (var i = 0; i < segments.length; i++) {
        var text = segments[i].trim();
        if (text.length && result.indexOf(text) < 0) result.push(text);
    }
    return result.length ? result : ["回送"];
}

function paintSlot(display, name, text, width, height, number) {
    var g = display.graphicsFor(name);
    g.setColor(java.awt.Color.BLACK);
    g.fillRect(0, 0, width, height);
    // Original pack: displayMaxLineHeight=1.5 model units. Screen planes
    // are 4 units high at the front, 3 at the side and number display.
    // Use this as an explicit ink-height cap; retain Minecraft pixel glyphs.
    var planeHeight = (!number && height === 228) ? 4 : 3;
    mcPaintText(g, text, width, height, height * 1.5 / planeHeight);
}

function createTrain(ctx, state, train) {
    state.side = TOKYU_SIDE_HELPER.create();
    state.head = TOKYU_HEAD_HELPER.create();
    state.tail = TOKYU_TAIL_HELPER.create();
    state.lastText = null;
}

function renderTrain(ctx, state, train) {
    if (!state.side) createTrain(ctx, state, train);
    var languages = destinationLanguages(train);
    var text = languages[Math.floor(Date.now() / TOKYU_CYCLE_MS) % languages.length];
    if (text !== state.lastText) {
        paintSlot(state.side, "destination", text, 512, 154, false);
        paintSlot(state.head, "destination", text, 512, 228, false);
        paintSlot(state.tail, "destination", text, 512, 228, false);
        paintSlot(state.head, "number", "000", 256, 192, true);
        paintSlot(state.tail, "number", "000", 256, 192, true);
        state.side.upload();
        state.head.upload();
        state.tail.upload();
        state.lastText = text;
    }
    var cars = train.trainCars();
    for (var car = 0; car < cars; car++) ctx.drawCarModel(state.side.model, car, null);
    if (cars > 0) {
        ctx.drawCarModel(state.head.model, 0, null);
        ctx.drawCarModel(state.tail.model, cars - 1, null);
    }
}

function disposeTrain(ctx, state, train) {
    if (state.side) state.side.close();
    if (state.head) state.head.close();
    if (state.tail) state.tail.close();
    state.side = state.head = state.tail = null;
}
