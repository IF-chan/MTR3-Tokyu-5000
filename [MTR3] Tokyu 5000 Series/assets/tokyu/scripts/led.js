// Tokyu 5000 LED overlay. Requires ANTE 1.1.0 train scripting.
// Original body model: NonPlayerCharacter. This overlay does not replace it.
include(Resources.id("mtrsteamloco:scripts/display_helper.js"));
include(Resources.id(typeof TOKYU_GEOMETRY_RESOURCE === "undefined"
    ? "tokyu:scripts/led_geometry.js" : TOKYU_GEOMETRY_RESOURCE));
include(Resources.id("tokyu:scripts/minecraft_font.js"));

var TOKYU_CYCLE_MS = 4000;
var TOKYU_COLOR = new java.awt.Color(0xFF9900);

function destinationLanguages(train, ctx) {
    // Match the native renderer's live client state, including mini trains.
    // Older callers can still use the ANTE wrapper without a context.
    var nativeTrain = ctx == null ? null : ctx.train;
    if (nativeTrain == null && typeof train.mtrTrain === "function") nativeTrain = train.mtrTrain();
    var onRoute = nativeTrain != null && typeof nativeTrain.getIsOnRoute === "function"
        ? nativeTrain.getIsOnRoute() : train.isOnRoute();
    if (!onRoute) return ["回送"];
    var value = null;
    // Use the live TrainClient destination, as MTR's native text renderer
    // does. ANTE's route-platform lookup can be empty despite being on-route;
    // an empty lookup must not immediately force the out-of-service label.
    if (nativeTrain != null) {
        var route = nativeTrain.getThisRoute();
        if (route != null) value = route.getDestination(nativeTrain.getCurrentStationIndex());
        if (value == null || String(value).trim().length === 0) {
            var lastStation = nativeTrain.getLastStation();
            if (lastStation != null) value = lastStation.name;
        }
    }
    // Retain the normal-length train's established ANTE lookup as fallback
    // when native client destination information has not arrived yet.
    if (value == null || String(value).trim().length === 0) {
        var platforms = train.getThisRoutePlatforms();
        if (platforms != null && platforms.size() > 0) {
            var index = train.getThisRoutePlatformsNextIndex();
            index = Math.max(0, Math.min(index, platforms.size() - 1));
            value = platforms.get(index).destinationName;
        }
    }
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
    var languages = destinationLanguages(train, ctx);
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
