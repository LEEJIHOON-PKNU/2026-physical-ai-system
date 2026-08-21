<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE eagle SYSTEM "eagle.dtd">
<eagle version="9.6.2">
<drawing>
<settings><setting alwaysvectorfont="no"/><setting verticaltext="up"/></settings>
<grid distance="1" unitdist="mm" unit="mm" style="lines" multiple="1" display="yes" altdistance="0.1" altunitdist="mm" altunit="mm"/>
<layers>
<layer number="1" name="Top" color="4" fill="1" visible="yes" active="yes"/>
<layer number="16" name="Bottom" color="1" fill="1" visible="yes" active="yes"/>
<layer number="17" name="Pads" color="2" fill="1" visible="yes" active="yes"/>
<layer number="18" name="Vias" color="2" fill="1" visible="yes" active="yes"/>
<layer number="19" name="Unrouted" color="6" fill="1" visible="yes" active="yes"/>
<layer number="20" name="Dimension" color="15" fill="1" visible="yes" active="yes"/>
<layer number="21" name="tPlace" color="7" fill="1" visible="yes" active="yes"/>
<layer number="22" name="bPlace" color="7" fill="1" visible="yes" active="yes"/>
<layer number="23" name="tOrigins" color="15" fill="1" visible="yes" active="yes"/>
<layer number="24" name="bOrigins" color="15" fill="1" visible="yes" active="yes"/>
<layer number="25" name="tNames" color="7" fill="1" visible="yes" active="yes"/>
<layer number="26" name="bNames" color="7" fill="1" visible="yes" active="yes"/>
<layer number="27" name="tValues" color="7" fill="1" visible="yes" active="yes"/>
<layer number="28" name="bValues" color="7" fill="1" visible="yes" active="yes"/>
<layer number="29" name="tStop" color="7" fill="3" visible="yes" active="yes"/>
<layer number="30" name="bStop" color="7" fill="6" visible="yes" active="yes"/>
<layer number="31" name="tCream" color="7" fill="4" visible="yes" active="yes"/>
<layer number="32" name="bCream" color="7" fill="5" visible="yes" active="yes"/>
<layer number="39" name="tKeepout" color="4" fill="11" visible="yes" active="yes"/>
<layer number="40" name="bKeepout" color="1" fill="11" visible="yes" active="yes"/>
<layer number="41" name="tRestrict" color="4" fill="10" visible="yes" active="yes"/>
<layer number="42" name="bRestrict" color="1" fill="10" visible="yes" active="yes"/>
<layer number="43" name="vRestrict" color="12" fill="10" visible="yes" active="yes"/>
<layer number="44" name="Drills" color="7" fill="1" visible="yes" active="yes"/>
<layer number="45" name="Holes" color="7" fill="1" visible="yes" active="yes"/>
<layer number="46" name="Milling" color="3" fill="1" visible="yes" active="yes"/>
<layer number="47" name="Measures" color="7" fill="1" visible="yes" active="yes"/>
<layer number="48" name="Document" color="7" fill="1" visible="yes" active="yes"/>
<layer number="49" name="Reference" color="7" fill="1" visible="yes" active="yes"/>
<layer number="51" name="tDocu" color="7" fill="1" visible="yes" active="yes"/>
<layer number="52" name="bDocu" color="7" fill="1" visible="yes" active="yes"/>
<layer number="91" name="Nets" color="2" fill="1" visible="yes" active="yes"/>
<layer number="92" name="Busses" color="1" fill="1" visible="yes" active="yes"/>
<layer number="93" name="Pins" color="2" fill="1" visible="yes" active="yes"/>
<layer number="94" name="Symbols" color="4" fill="1" visible="yes" active="yes"/>
<layer number="95" name="Names" color="7" fill="1" visible="yes" active="yes"/>
<layer number="96" name="Values" color="7" fill="1" visible="yes" active="yes"/>
<layer number="97" name="Info" color="7" fill="1" visible="yes" active="yes"/>
<layer number="98" name="Guide" color="6" fill="1" visible="yes" active="yes"/>
</layers>
<schematic xreflabel="%F%N/%S.%C%R" xrefpart="/%S.%C%R">
<libraries><library name="csi_node"><packages><package name="C1206">
<wire x1="-2.4" y1="1.25" x2="2.4" y2="1.25" width="0.15" layer="21"/>
<wire x1="-2.4" y1="-1.25" x2="2.4" y2="-1.25" width="0.15" layer="21"/>
<smd name="1" x="-1.55" y="0" dx="1.5" dy="1.8" layer="1"/>
<smd name="2" x="1.55" y="0" dx="1.5" dy="1.8" layer="1"/>
<text x="-2.4" y="1.65" size="1" layer="25">&gt;NAME</text>
<text x="-2.4" y="-2.65" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="F1812">
<wire x1="-3.1" y1="2.05" x2="3.1" y2="2.05" width="0.15" layer="21"/>
<wire x1="-3.1" y1="-2.05" x2="3.1" y2="-2.05" width="0.15" layer="21"/>
<smd name="1" x="-2.1" y="0" dx="1.5" dy="3.2" layer="1"/>
<smd name="2" x="2.1" y="0" dx="1.5" dy="3.2" layer="1"/>
<text x="-3.1" y="2.45" size="1" layer="25">&gt;NAME</text>
<text x="-3.1" y="-3.45" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="HDR-1X2-254">
<pad name="1" x="0" y="1.27" drill="1" diameter="1.7" shape="square"/>
<pad name="2" x="0" y="-1.27" drill="1" diameter="1.7" shape="round"/>
<text x="-1.27" y="2.94" size="1" layer="25">&gt;NAME</text>
<text x="-1.27" y="-3.94" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="HOLDER-18650-SMT-BB521">
<wire x1="-37.5" y1="10.35" x2="37.5" y2="10.35" width="0.15" layer="21"/>
<wire x1="-37.5" y1="-10.35" x2="37.5" y2="-10.35" width="0.15" layer="21"/>
<wire x1="-38.55" y1="5.2" x2="-38.55" y2="10.35" width="0.15" layer="21"/>
<wire x1="-38.55" y1="-5.2" x2="-38.55" y2="-10.35" width="0.15" layer="21"/>
<wire x1="38.55" y1="5.2" x2="38.55" y2="10.35" width="0.15" layer="21"/>
<wire x1="38.55" y1="-5.2" x2="38.55" y2="-10.35" width="0.15" layer="21"/>
<smd name="+" x="-40" y="0" dx="6" dy="9" layer="1"/>
<smd name="-" x="40" y="0" dx="6" dy="9" layer="1"/>
<text x="-44.1" y="10.75" size="1" layer="25">&gt;NAME</text>
<text x="-44.1" y="-11.75" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="LED0805">
<wire x1="-1.9" y1="1.05" x2="1.9" y2="1.05" width="0.15" layer="21"/>
<wire x1="-1.9" y1="-1.05" x2="1.9" y2="-1.05" width="0.15" layer="21"/>
<wire x1="1.9" y1="1.05" x2="1.9" y2="-1.05" width="0.15" layer="21"/>
<smd name="A" x="-0.95" y="0" dx="1.2" dy="1.4" layer="1"/>
<smd name="K" x="0.95" y="0" dx="1.2" dy="1.4" layer="1"/>
<text x="-1.9" y="1.45" size="1" layer="25">&gt;NAME</text>
<text x="-1.9" y="-2.45" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="R0805">
<wire x1="-1.9" y1="1.05" x2="1.9" y2="1.05" width="0.15" layer="21"/>
<wire x1="-1.9" y1="-1.05" x2="1.9" y2="-1.05" width="0.15" layer="21"/>
<smd name="1" x="-0.95" y="0" dx="1.2" dy="1.4" layer="1"/>
<smd name="2" x="0.95" y="0" dx="1.2" dy="1.4" layer="1"/>
<text x="-1.9" y="1.45" size="1" layer="25">&gt;NAME</text>
<text x="-1.9" y="-2.45" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="SOT23">
<wire x1="2" y1="-1.6" x2="2" y2="1.6" width="0.15" layer="21"/>
<circle x="-2.5" y="-2.4" radius="0.22" width="0.15" layer="21"/>
<smd name="G" x="-0.95" y="-1.1" dx="1.1" dy="1.5" layer="1"/>
<smd name="S" x="0.95" y="-1.1" dx="1.1" dy="1.5" layer="1"/>
<smd name="D" x="0" y="1.1" dx="1.1" dy="1.5" layer="1"/>
<text x="-2.5" y="2.3" size="1" layer="25">&gt;NAME</text>
<text x="-2.5" y="-3.8" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="SW-TOGGLE-AT1D-2M3">
<wire x1="-2.9" y1="-4.2" x2="-2.9" y2="4.2" width="0.15" layer="21"/>
<wire x1="2.9" y1="-4.2" x2="2.9" y2="4.2" width="0.15" layer="21"/>
<pad name="1" x="0" y="2.54" drill="1.05" diameter="1.9" shape="square"/>
<pad name="2" x="0" y="0" drill="1.05" diameter="1.9" shape="round"/>
<pad name="3" x="0" y="-2.54" drill="1.05" diameter="1.9" shape="round"/>
<text x="-2.9" y="4.6" size="1" layer="25">&gt;NAME</text>
<text x="-2.9" y="-5.6" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="XIAO-THT-2X7">
<wire x1="-8.9" y1="-10.5" x2="8.9" y2="-10.5" width="0.15" layer="21"/>
<wire x1="8.9" y1="-10.5" x2="8.9" y2="10.5" width="0.15" layer="21"/>
<wire x1="8.9" y1="10.5" x2="-8.9" y2="10.5" width="0.15" layer="21"/>
<wire x1="-8.9" y1="10.5" x2="-8.9" y2="-10.5" width="0.15" layer="21"/>
<wire x1="-3.5" y1="10.5" x2="-3.5" y2="12" width="0.15" layer="21"/>
<wire x1="3.5" y1="10.5" x2="3.5" y2="12" width="0.15" layer="21"/>
<wire x1="-3.5" y1="12" x2="3.5" y2="12" width="0.15" layer="21"/>
<wire x1="-2" y1="-10.5" x2="-2" y2="-11.8" width="0.15" layer="21"/>
<wire x1="2" y1="-10.5" x2="2" y2="-11.8" width="0.15" layer="21"/>
<wire x1="-2" y1="-11.8" x2="2" y2="-11.8" width="0.15" layer="21"/>
<pad name="D0" x="-7.625" y="7.62" drill="1" diameter="1.7" shape="square"/>
<pad name="D1" x="-7.625" y="5.08" drill="1" diameter="1.7" shape="round"/>
<pad name="D2" x="-7.625" y="2.54" drill="1" diameter="1.7" shape="round"/>
<pad name="D3" x="-7.625" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="D4" x="-7.625" y="-2.54" drill="1" diameter="1.7" shape="round"/>
<pad name="D5" x="-7.625" y="-5.08" drill="1" diameter="1.7" shape="round"/>
<pad name="D6" x="-7.625" y="-7.62" drill="1" diameter="1.7" shape="round"/>
<pad name="5V" x="7.625" y="7.62" drill="1" diameter="1.7" shape="round"/>
<pad name="GND" x="7.625" y="5.08" drill="1" diameter="1.7" shape="round"/>
<pad name="3V3" x="7.625" y="2.54" drill="1" diameter="1.7" shape="round"/>
<pad name="D10" x="7.625" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="D9" x="7.625" y="-2.54" drill="1" diameter="1.7" shape="round"/>
<pad name="D8" x="7.625" y="-5.08" drill="1" diameter="1.7" shape="round"/>
<pad name="D7" x="7.625" y="-7.62" drill="1" diameter="1.7" shape="round"/>
<text x="-8.9" y="12.4" size="1" layer="25">&gt;NAME</text>
<text x="-8.9" y="-13.2" size="1" layer="27">&gt;VALUE</text>
</package></packages><symbols><symbol name="C1206">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="F1812">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="HDR-1X2-254">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="HOLDER-18650-SMT-BB521">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="+" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="-" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="LED0805">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="A" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="K" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="R0805">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="SOT23">
<wire x1="0" y1="-5.08" x2="12.7" y2="-5.08" width="0.254" layer="94"/>
<wire x1="12.7" y1="-5.08" x2="12.7" y2="5.08" width="0.254" layer="94"/>
<wire x1="12.7" y1="5.08" x2="0" y2="5.08" width="0.254" layer="94"/>
<wire x1="0" y1="5.08" x2="0" y2="-5.08" width="0.254" layer="94"/>
<text x="0" y="5.88" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-7.68" size="1.778" layer="96">&gt;VALUE</text>
<pin name="G" x="-2.54" y="2.54" visible="pin" length="short" direction="pas"/>
<pin name="S" x="-2.54" y="0" visible="pin" length="short" direction="pas"/>
<pin name="D" x="-2.54" y="-2.54" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="SW-TOGGLE-AT1D-2M3">
<wire x1="0" y1="-5.08" x2="12.7" y2="-5.08" width="0.254" layer="94"/>
<wire x1="12.7" y1="-5.08" x2="12.7" y2="5.08" width="0.254" layer="94"/>
<wire x1="12.7" y1="5.08" x2="0" y2="5.08" width="0.254" layer="94"/>
<wire x1="0" y1="5.08" x2="0" y2="-5.08" width="0.254" layer="94"/>
<text x="0" y="5.88" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-7.68" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="2.54" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="0" visible="pin" length="short" direction="pas"/>
<pin name="3" x="-2.54" y="-2.54" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="XIAO-THT-2X7">
<wire x1="0" y1="-19.05" x2="17.78" y2="-19.05" width="0.254" layer="94"/>
<wire x1="17.78" y1="-19.05" x2="17.78" y2="19.05" width="0.254" layer="94"/>
<wire x1="17.78" y1="19.05" x2="0" y2="19.05" width="0.254" layer="94"/>
<wire x1="0" y1="19.05" x2="0" y2="-19.05" width="0.254" layer="94"/>
<text x="0" y="19.85" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-21.65" size="1.778" layer="96">&gt;VALUE</text>
<pin name="D0" x="-2.54" y="16.51" visible="pin" length="short" direction="pas"/>
<pin name="D1" x="-2.54" y="13.97" visible="pin" length="short" direction="pas"/>
<pin name="D2" x="-2.54" y="11.43" visible="pin" length="short" direction="pas"/>
<pin name="D3" x="-2.54" y="8.89" visible="pin" length="short" direction="pas"/>
<pin name="D4" x="-2.54" y="6.35" visible="pin" length="short" direction="pas"/>
<pin name="D5" x="-2.54" y="3.81" visible="pin" length="short" direction="pas"/>
<pin name="D6" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="5V" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
<pin name="GND" x="-2.54" y="-3.81" visible="pin" length="short" direction="pas"/>
<pin name="3V3" x="-2.54" y="-6.35" visible="pin" length="short" direction="pas"/>
<pin name="D10" x="-2.54" y="-8.89" visible="pin" length="short" direction="pas"/>
<pin name="D9" x="-2.54" y="-11.43" visible="pin" length="short" direction="pas"/>
<pin name="D8" x="-2.54" y="-13.97" visible="pin" length="short" direction="pas"/>
<pin name="D7" x="-2.54" y="-16.51" visible="pin" length="short" direction="pas"/>
</symbol></symbols><devicesets><deviceset name="C1206" prefix="U"><gates><gate name="G$1" symbol="C1206" x="0" y="0"/></gates><devices><device name="" package="C1206"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="F1812" prefix="U"><gates><gate name="G$1" symbol="F1812" x="0" y="0"/></gates><devices><device name="" package="F1812"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="HDR-1X2-254" prefix="U"><gates><gate name="G$1" symbol="HDR-1X2-254" x="0" y="0"/></gates><devices><device name="" package="HDR-1X2-254"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="HOLDER-18650-SMT-BB521" prefix="U"><gates><gate name="G$1" symbol="HOLDER-18650-SMT-BB521" x="0" y="0"/></gates><devices><device name="" package="HOLDER-18650-SMT-BB521"><connects><connect gate="G$1" pin="+" pad="+"/>
<connect gate="G$1" pin="-" pad="-"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="LED0805" prefix="U"><gates><gate name="G$1" symbol="LED0805" x="0" y="0"/></gates><devices><device name="" package="LED0805"><connects><connect gate="G$1" pin="A" pad="A"/>
<connect gate="G$1" pin="K" pad="K"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="R0805" prefix="U"><gates><gate name="G$1" symbol="R0805" x="0" y="0"/></gates><devices><device name="" package="R0805"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="SOT23" prefix="U"><gates><gate name="G$1" symbol="SOT23" x="0" y="0"/></gates><devices><device name="" package="SOT23"><connects><connect gate="G$1" pin="G" pad="G"/>
<connect gate="G$1" pin="S" pad="S"/>
<connect gate="G$1" pin="D" pad="D"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="SW-TOGGLE-AT1D-2M3" prefix="U"><gates><gate name="G$1" symbol="SW-TOGGLE-AT1D-2M3" x="0" y="0"/></gates><devices><device name="" package="SW-TOGGLE-AT1D-2M3"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="3" pad="3"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="XIAO-THT-2X7" prefix="U"><gates><gate name="G$1" symbol="XIAO-THT-2X7" x="0" y="0"/></gates><devices><device name="" package="XIAO-THT-2X7"><connects><connect gate="G$1" pin="D0" pad="D0"/>
<connect gate="G$1" pin="D1" pad="D1"/>
<connect gate="G$1" pin="D2" pad="D2"/>
<connect gate="G$1" pin="D3" pad="D3"/>
<connect gate="G$1" pin="D4" pad="D4"/>
<connect gate="G$1" pin="D5" pad="D5"/>
<connect gate="G$1" pin="D6" pad="D6"/>
<connect gate="G$1" pin="5V" pad="5V"/>
<connect gate="G$1" pin="GND" pad="GND"/>
<connect gate="G$1" pin="3V3" pad="3V3"/>
<connect gate="G$1" pin="D10" pad="D10"/>
<connect gate="G$1" pin="D9" pad="D9"/>
<connect gate="G$1" pin="D8" pad="D8"/>
<connect gate="G$1" pin="D7" pad="D7"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset></devicesets></library></libraries>
<attributes/>
<variantdefs/>
<classes><class number="0" name="default" width="0.2" drill="0.3"/></classes>
<parts>
<part name="U1" library="csi_node" deviceset="XIAO-THT-2X7" device="" value="XIAO ESP32-C6"/>
<part name="J2" library="csi_node" deviceset="HDR-1X2-254" device="" value="B+/B-"/>
<part name="C1" library="csi_node" deviceset="C1206" device="" value="22uF/10V"/>
<part name="R1" library="csi_node" deviceset="R0805" device="" value="4.7k"/>
<part name="D1" library="csi_node" deviceset="LED0805" device="" value="GREEN"/>
<part name="SW1" library="csi_node" deviceset="SW-TOGGLE-AT1D-2M3" device="" value="AT1D-2M3"/>
<part name="R2" library="csi_node" deviceset="R0805" device="" value="100k"/>
<part name="Q1" library="csi_node" deviceset="SOT23" device="" value="AO3401A"/>
<part name="F1" library="csi_node" deviceset="F1812" device="" value="PTC 1.1A"/>
<part name="BT1" library="csi_node" deviceset="HOLDER-18650-SMT-BB521" device="" value="18650 SMT"/>
</parts>
<sheets><sheet><plain><text x="10" y="175" size="3.048" layer="97">CSI-NODE-PWR v2.2 - Wi-Fi CSI Node Power Carrier</text><text x="10" y="169" size="1.778" layer="97">XIAO ESP32-C6 + 18650 Li-ion (Samsung SDI, button top) + Coms BB521 SMT holder + AT1D-2M3 + U.FL antenna</text><text x="10" y="164" size="1.778" layer="97">Power path: BT1+ -&gt; F1(PTC) -&gt; Q1(P-MOS) -&gt; VSYS -&gt; J2 (B+/B-) -&gt; XIAO underside BAT pads.</text><text x="10" y="159" size="1.778" layer="97">NOTE: SW1 controls Q1 gate only. Keep SW1 ON while charging via USB-C. External antenna needs GPIO3=LOW and GPIO14=HIGH.</text></plain>
<instances>
<instance part="U1" gate="G$1" x="20" y="124.95"/>
<instance part="J2" gate="G$1" x="80" y="140.19"/>
<instance part="C1" gate="G$1" x="140" y="140.19"/>
<instance part="R1" gate="G$1" x="200" y="140.19"/>
<instance part="D1" gate="G$1" x="80" y="120.57"/>
<instance part="SW1" gate="G$1" x="140" y="119.3"/>
<instance part="R2" gate="G$1" x="200" y="120.57"/>
<instance part="Q1" gate="G$1" x="80" y="99.68"/>
<instance part="F1" gate="G$1" x="200" y="100.95"/>
<instance part="BT1" gate="G$1" x="140" y="98.41"/>
</instances>
<busses/>
<nets>
<net name="VBAT+" class="0"><segment><pinref part="BT1" gate="G$1" pin="+"/><wire x1="137.46" y1="99.68" x2="129.84" y2="99.68" width="0.1524" layer="91"/><label x="130.06" y="100.28" size="1.27" layer="95"/></segment><segment><pinref part="F1" gate="G$1" pin="2"/><wire x1="197.46" y1="99.68" x2="189.84" y2="99.68" width="0.1524" layer="91"/><label x="190.06" y="100.28" size="1.27" layer="95"/></segment></net>
<net name="VBAT_F" class="0"><segment><pinref part="F1" gate="G$1" pin="1"/><wire x1="197.46" y1="102.22" x2="189.84" y2="102.22" width="0.1524" layer="91"/><label x="190.06" y="102.82" size="1.27" layer="95"/></segment><segment><pinref part="Q1" gate="G$1" pin="S"/><wire x1="77.46" y1="99.68" x2="69.84" y2="99.68" width="0.1524" layer="91"/><label x="70.06" y="100.28" size="1.27" layer="95"/></segment><segment><pinref part="R2" gate="G$1" pin="1"/><wire x1="197.46" y1="121.84" x2="189.84" y2="121.84" width="0.1524" layer="91"/><label x="190.06" y="122.44" size="1.27" layer="95"/></segment></net>
<net name="GATE" class="0"><segment><pinref part="R2" gate="G$1" pin="2"/><wire x1="197.46" y1="119.3" x2="189.84" y2="119.3" width="0.1524" layer="91"/><label x="190.06" y="119.9" size="1.27" layer="95"/></segment><segment><pinref part="Q1" gate="G$1" pin="G"/><wire x1="77.46" y1="102.22" x2="69.84" y2="102.22" width="0.1524" layer="91"/><label x="70.06" y="102.82" size="1.27" layer="95"/></segment><segment><pinref part="SW1" gate="G$1" pin="2"/><wire x1="137.46" y1="119.3" x2="129.84" y2="119.3" width="0.1524" layer="91"/><label x="130.06" y="119.9" size="1.27" layer="95"/></segment></net>
<net name="VSYS" class="0"><segment><pinref part="Q1" gate="G$1" pin="D"/><wire x1="77.46" y1="97.14" x2="69.84" y2="97.14" width="0.1524" layer="91"/><label x="70.06" y="97.74" size="1.27" layer="95"/></segment><segment><pinref part="C1" gate="G$1" pin="1"/><wire x1="137.46" y1="141.46" x2="129.84" y2="141.46" width="0.1524" layer="91"/><label x="130.06" y="142.06" size="1.27" layer="95"/></segment><segment><pinref part="R1" gate="G$1" pin="1"/><wire x1="197.46" y1="141.46" x2="189.84" y2="141.46" width="0.1524" layer="91"/><label x="190.06" y="142.06" size="1.27" layer="95"/></segment><segment><pinref part="J2" gate="G$1" pin="1"/><wire x1="77.46" y1="141.46" x2="69.84" y2="141.46" width="0.1524" layer="91"/><label x="70.06" y="142.06" size="1.27" layer="95"/></segment></net>
<net name="LED_A" class="0"><segment><pinref part="R1" gate="G$1" pin="2"/><wire x1="197.46" y1="138.92" x2="189.84" y2="138.92" width="0.1524" layer="91"/><label x="190.06" y="139.52" size="1.27" layer="95"/></segment><segment><pinref part="D1" gate="G$1" pin="A"/><wire x1="77.46" y1="121.84" x2="69.84" y2="121.84" width="0.1524" layer="91"/><label x="70.06" y="122.44" size="1.27" layer="95"/></segment></net>
<net name="GND" class="0"><segment><pinref part="BT1" gate="G$1" pin="-"/><wire x1="137.46" y1="97.14" x2="129.84" y2="97.14" width="0.1524" layer="91"/><label x="130.06" y="97.74" size="1.27" layer="95"/></segment><segment><pinref part="C1" gate="G$1" pin="2"/><wire x1="137.46" y1="138.92" x2="129.84" y2="138.92" width="0.1524" layer="91"/><label x="130.06" y="139.52" size="1.27" layer="95"/></segment><segment><pinref part="D1" gate="G$1" pin="K"/><wire x1="77.46" y1="119.3" x2="69.84" y2="119.3" width="0.1524" layer="91"/><label x="70.06" y="119.9" size="1.27" layer="95"/></segment><segment><pinref part="SW1" gate="G$1" pin="1"/><wire x1="137.46" y1="121.84" x2="129.84" y2="121.84" width="0.1524" layer="91"/><label x="130.06" y="122.44" size="1.27" layer="95"/></segment><segment><pinref part="J2" gate="G$1" pin="2"/><wire x1="77.46" y1="138.92" x2="69.84" y2="138.92" width="0.1524" layer="91"/><label x="70.06" y="139.52" size="1.27" layer="95"/></segment><segment><pinref part="U1" gate="G$1" pin="GND"/><wire x1="17.46" y1="121.14" x2="9.84" y2="121.14" width="0.1524" layer="91"/><label x="10.06" y="121.74" size="1.27" layer="95"/></segment></net>
</nets>
</sheet></sheets>
</schematic>
</drawing>
</eagle>
