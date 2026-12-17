import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import vendor.cn.zbx1425.mtrsteamloco.org.mozilla.javascript.*;

/** Executes the actual LED script in ANTE's bundled Rhino, with GPU calls mocked.
 * java --class-path ANTE.jar tests/LedSmokeTest.java PACK_DIRECTORY
 */
class LedSmokeTest {
    public static class GameResources {
        final java.util.zip.ZipFile jar;
        final Path assets;
        GameResources(String gameJar, String assetRoot) throws Exception {jar=new java.util.zip.ZipFile(gameJar);assets=Path.of(assetRoot);}
        public java.io.InputStream readStream(String id) throws Exception {
            String key=id.replace(':','/');
            if(key.equals("minecraft/font/unifont.zip")) return Files.newInputStream(assets.resolve("objects/a6/a661b5622172ea1ce1fa9ec78fad484d118e5689"));
            return jar.getInputStream(jar.getEntry("assets/"+key));
        }
        public String readString(String id) throws Exception {try(var s=readStream(id)){return new String(s.readAllBytes(),StandardCharsets.UTF_8);}}
    }
    public static void main(String[] args) throws Exception {
        Context cx=Context.enter();
        try {
            cx.setLanguageVersion(Context.VERSION_ES6);
            Scriptable scope=cx.initStandardObjects();
            cx.evaluateString(scope,"""
                function include(x) {}
                var Resources={id:function(x){return x;}};
                var uploads=0, draws=0, closes=0;
                function DisplayHelper(cfg){this.cfg=cfg;}
                DisplayHelper.prototype.create=function(){
                    var image=new java.awt.image.BufferedImage(768,228,2);
                    var g=image.createGraphics();
                    return {model:{},graphicsFor:function(name){
                        g.setTransform(new java.awt.geom.AffineTransform());
                        if(name==='number')g.translate(512,0);
                        return g;
                    },upload:function(){uploads++;},close:function(){closes++;g.dispose();}};
                };
                function assertTrue(value,msg){if(!value)throw new Error(msg);}
                ""","mock",1,null);
            ScriptableObject.putProperty(scope,"gameResources",Context.javaToJS(new GameResources(args[1],args[2]),scope));
            cx.evaluateString(scope,"Resources.readStream=function(id){return gameResources.readStream(id);}; Resources.readString=function(id){return gameResources.readString(id);};", "resources",1,null);
            Path scripts=Path.of(args[0],"assets","tokyu","scripts");
            for(String name:new String[]{"led_geometry.js","minecraft_font.js","led.js"})
                cx.evaluateString(scope,Files.readString(scripts.resolve(name),StandardCharsets.UTF_8),name,1,null);
            cx.evaluateString(scope,"""
                var values=[], onRoute=false, next=0;
                var train={isOnRoute:function(){return onRoute;},
                    getThisRoutePlatforms:function(){return {size:function(){return values.length;},get:function(i){return values[i];}};},
                    getThisRoutePlatformsNextIndex:function(){return next;},trainCars:function(){return 3;}};
                var ctx={drawCarModel:function(model,car,pose){assertTrue(car>=0&&car<3,'car');draws++;}};
                var state={};
                assertTrue(destinationLanguages(train)[0]==='回送','off route');
                onRoute=true;
                assertTrue(destinationLanguages(train)[0]==='回送','empty list');
                values=[{destinationName:'渋谷|Shibuya||metadata'}];next=1;
                var langs=destinationLanguages(train);
                assertTrue(langs.length===2 && langs[0]==='渋谷' && langs[1]==='Shibuya','languages/terminal index');
                values=[{destinationName:'   | '}];
                assertTrue(destinationLanguages(train)[0]==='回送','blank');
                values=[{destinationName:null}];
                assertTrue(destinationLanguages(train)[0]==='回送','null');
                assertTrue(mcGlyph(48).pixels.length>0,'Minecraft digit bitmap');
                assertTrue(mcGlyph(0x56de).pixels.length>0,'Minecraft CJK Unihex');
                for(var spec of [[512,228,85.5],[512,154,77],[256,192,96]]) {
                    for(var text of ['回送','渋谷','Shibuya','000']) {
                        var layout=mcTextLayout(text,spec[0],spec[1],spec[2]);
                        var center=layout.y+(layout.minY+layout.maxY)*layout.scale/2;
                        assertTrue(Math.abs(center-spec[1]/2)<=0.5,'vertical ink center');
                        assertTrue((layout.maxY-layout.minY)*layout.scale<=spec[2],'source height cap');
                    }
                }
                createTrain(ctx,state,train);renderTrain(ctx,state,train);renderTrain(ctx,state,train);
                assertTrue(uploads===3,'only upload when text changes');
                assertTrue(draws===10,'3 sides + 2 heads per frame');
                disposeTrain(ctx,state,train);
                assertTrue(closes===3,'dispose textures');
                ""","tests",1,null);
            cx.evaluateString(scope,Files.readString(scripts.resolve("led_white.js"),StandardCharsets.UTF_8),"led_white.js",1,null);
            cx.evaluateString(scope,"""
                assertTrue((TOKYU_COLOR.getRGB() & 0xffffff)===0xffffff,'white LED override');
                train.trainCars=function(){return 4;};
                ctx.drawCarModel=function(model,car,pose){assertTrue(car>=0&&car<4,'four-car index');draws++;};
                uploads=0;draws=0;closes=0;state={};
                createTrain(ctx,state,train);renderTrain(ctx,state,train);
                assertTrue(draws===6,'4 side models + 2 cab models');
                assertTrue(uploads===3,'white textures uploaded');
                disposeTrain(ctx,state,train);assertTrue(closes===3,'white textures disposed');
                ""","white-tests",1,null);
            cx.evaluateString(scope,Files.readString(scripts.resolve("led_geometry_mini.js"),StandardCharsets.UTF_8),"led_geometry_mini.js",1,null);
            cx.evaluateString(scope,Files.readString(scripts.resolve("led_mini.js"),StandardCharsets.UTF_8),"led_mini.js",1,null);
            cx.evaluateString(scope,Files.readString(scripts.resolve("led.js"),StandardCharsets.UTF_8),"led.js",1,null);
            cx.evaluateString(scope,"""
                assertTrue(TOKYU_GEOMETRY_RESOURCE==='tokyu:scripts/led_geometry_mini.js','mini geometry resource');
                assertTrue((TOKYU_COLOR.getRGB()&0xffffff)===0xff9900,'mini orange LED');
                train.trainCars=function(){return 6;};
                ctx.drawCarModel=function(model,car,pose){assertTrue(car>=0&&car<6,'mini car index');draws++;};
                uploads=0;draws=0;closes=0;state={};
                createTrain(ctx,state,train);renderTrain(ctx,state,train);
                assertTrue(draws===8,'6 mini sides + 2 cabs');
                // Regression: an operating mini with empty ANTE platform data
                // must use the same live destination as MTR's native renderer.
                values=[];onRoute=false;
                var liveOnRoute=true, destination=null, terminal='渋谷|Shibuya';
                ctx.train={getIsOnRoute:function(){return liveOnRoute;},
                    getThisRoute:function(){return {getDestination:function(index){return destination;}};},
                    getCurrentStationIndex:function(){return 2;},
                    getLastStation:function(){return terminal===null?null:{name:terminal};}};
                assertTrue(destinationLanguages(train,ctx)[0]==='渋谷','mini live terminal despite empty platform cache');
                renderTrain(ctx,state,train);
                assertTrue(state.lastText==='渋谷'||state.lastText==='Shibuya','mini updates from out of service to destination');
                destination='急行 渋谷|Express Shibuya';
                assertTrue(destinationLanguages(train,ctx)[0]==='急行 渋谷','custom route destination wins');
                destination=null;terminal=null;
                values=[{destinationName:'横浜|Yokohama'}];
                assertTrue(destinationLanguages(train,ctx)[0]==='横浜','ANTE destination fallback');
                liveOnRoute=false;
                assertTrue(destinationLanguages(train,ctx)[0]==='回送','genuine out of service ignores stale destination');
                delete ctx.train;onRoute=true;
                disposeTrain(ctx,state,train);assertTrue(closes===3,'mini cleanup');
                ""","mini-tests",1,null);
            cx.evaluateString(scope,Files.readString(scripts.resolve("led_mini_white.js"),StandardCharsets.UTF_8),"led_mini_white.js",1,null);
            cx.evaluateString(scope,"assertTrue((TOKYU_COLOR.getRGB()&0xffffff)===0xffffff,'release mini white LED'); assertTrue(TOKYU_GEOMETRY_RESOURCE==='tokyu:scripts/led_geometry_mini.js','release mini geometry preserved');", "release-tests",1,null);
            System.out.println("PASS: ANTE Rhino destination, pixel layout, normal/mini and orange/white variants.");
        } finally {Context.exit();}
    }
}
